from datetime import datetime, timezone
import logging
import uuid
from typing import Dict, Any, Optional, Literal
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status
from langchain_core.messages import HumanMessage, AIMessage

from dependencies import get_current_user, get_supabase_admin
from services.agentic.supervisor import get_compiled_graph
from services.agentic.memory import load_user_context

logger = logging.getLogger(__name__)

router = APIRouter(tags=["agent"])

class ChatRequest(BaseModel):
    message: str
    thread_id: str

class ApproveRequest(BaseModel):
    approval_id: str
    action: Literal["approved", "rejected", "modified"]
    modified_draft: Optional[Dict[str, Any]] = None


@router.post("/chat")
async def chat_with_agent(req: ChatRequest, user: Dict[str, Any] = Depends(get_current_user)):
    """
    Submits a message to the Agentic Supervisor, routing it to the appropriate specialized agents,
    saving history, and capturing approvals.
    """
    user_id = user["user_id"]
    # RLS enforcement constraint: thread_id must start with "user_id:"
    full_thread_id = f"{user_id}:{req.thread_id}"
    
    db = get_supabase_admin()
    graph = get_compiled_graph()
    config = {"configurable": {"thread_id": full_thread_id}}
    
    try:
        # 1. Fetch current graph state
        state = await graph.aget_state(config)
        
        # 2. Hydrate user profile details (resume, gpi, roadmap etc.) if state is empty/new
        if not state.values or not state.values.get("resume_text"):
            logger.info(f"Hydrating new agent thread state for user: {user_id}")
            user_context = await load_user_context(db, user_id)
            await graph.aupdate_state(
                config, 
                {
                    "user_id": user_id,
                    "thread_id": full_thread_id,
                    **user_context
                },
                as_node="supervisor"
            )
            
        # 3. Persist user's message to the conversation log database
        db.table("agent_conversations").insert({
            "user_id": user_id,
            "thread_id": full_thread_id,
            "sender": "user",
            "content": req.message
        }).execute()
        
        # 4. Invoke graph execution with the new message
        state_update = await graph.ainvoke(
            {"messages": [HumanMessage(content=req.message)]},
            config
        )
        
        # 5. Check if HITL approval has been requested
        pending_approval_id = state_update.get("pending_approval_id")
        approval_status = state_update.get("approval_status")
        
        if pending_approval_id and approval_status == "pending":
            approval_type = state_update.get("approval_type")
            approval_draft = state_update.get("approval_draft")
            
            # Save the approval request to supabase
            db.table("agent_approvals").insert({
                "id": pending_approval_id,
                "user_id": user_id,
                "thread_id": full_thread_id,
                "approval_type": approval_type,
                "draft_content": approval_draft,
                "status": "pending"
            }).execute()
            
            logger.info(f"Chat execution paused: Awaiting approval for {approval_type}")
            
        # 6. Extract the final agent message and persist it to conversation logs
        messages = state_update.get("messages", [])
        if messages:
            last_msg = messages[-1]
            sender = getattr(last_msg, "name", "assistant") or "assistant"
            content = last_msg.content
            
            db.table("agent_conversations").insert({
                "user_id": user_id,
                "thread_id": full_thread_id,
                "sender": sender,
                "content": content
            }).execute()
            
            return {
                "message": content,
                "sender": sender,
                "pending_approval": {
                    "id": pending_approval_id,
                    "type": state_update.get("approval_type"),
                    "draft": state_update.get("approval_draft")
                } if pending_approval_id and approval_status == "pending" else None
            }
            
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Agent failed to produce a response."
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in agentic chat route: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Agent execution failed.",
        )


@router.post("/approve")
async def resolve_approval(req: ApproveRequest, user: Dict[str, Any] = Depends(get_current_user)):
    """
    Submits user choice (Approve / Reject / Modify) for a pending draft.
    Uses an atomic conditional claim against existing status values and staged
    recovery without blind rollback after graph state mutation begins.
    Note: outreach_draft_tool only prepares draft text; no external message is sent.
    """
    user_id = user["user_id"]
    db = get_supabase_admin()

    # 1. Verify ownership of the approval task
    query = (
        db.table("agent_approvals")
        .select("*")
        .eq("id", req.approval_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    rows = query.data or []
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval task not found or unauthorized access.",
        )

    approval_record = rows[0]
    if req.action == "modified" and not req.modified_draft:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="modified_draft is required when action is 'modified'.",
        )

    full_thread_id = approval_record["thread_id"]
    original_draft = approval_record["draft_content"]
    draft_content = req.modified_draft if req.action == "modified" else original_draft
    claim_ts = datetime.now(timezone.utc).isoformat()

    # 2. Atomic conditional claim (existing schema CHECK allows pending|approved|rejected|modified)
    claim_res = (
        db.table("agent_approvals")
        .update({
            "status": req.action,
            "draft_content": draft_content,
            "updated_at": claim_ts,
        })
        .eq("id", req.approval_id)
        .eq("user_id", user_id)
        .eq("status", "pending")
        .execute()
    )
    if not (claim_res.data or []):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Approval task has already been resolved or is being processed.",
        )

    def _rollback_pre_mutation(stage: str) -> None:
        """Roll back ONLY when failure occurred before any graph state mutation call."""
        try:
            (
                db.table("agent_approvals")
                .update({
                    "status": "pending",
                    "draft_content": original_draft,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                })
                .eq("id", req.approval_id)
                .eq("user_id", user_id)
                .eq("status", req.action)
                .eq("updated_at", claim_ts)
                .execute()
            )
        except Exception as rollback_err:
            logger.error(
                "Approval rollback failed; manual reconciliation required "
                "(approval_id=%s thread_id=%s stage=%s error=%s)",
                req.approval_id,
                full_thread_id,
                stage,
                rollback_err,
            )

    def _collect_msg_snapshot(state_snapshot: Any) -> tuple[Optional[str], set[str], int]:
        cfg = getattr(state_snapshot, "config", None) or {}
        checkpoint_id = (cfg.get("configurable") or {}).get("checkpoint_id")
        values = getattr(state_snapshot, "values", None) or {}
        msgs = values.get("messages") or []
        msg_ids = {str(getattr(m, "id")) for m in msgs if getattr(m, "id", None)}
        return checkpoint_id, msg_ids, len(msgs)

    # 3. Prepare graph handle and config (pre-mutation; safe to roll back on failure)
    try:
        graph = get_compiled_graph()
        config = {"configurable": {"thread_id": full_thread_id}}
        await graph.aget_state(config)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Pre-mutation graph preparation failed (approval_id=%s thread_id=%s stage=pre_mutation): %s",
            req.approval_id,
            full_thread_id,
            e,
        )
        _rollback_pre_mutation("pre_mutation")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Resuming agent execution failed.",
        )

    # 4. Rejected path: terminate via supervisor conditional edge; NEVER invoke graph execution
    if req.action == "rejected":
        try:
            await graph.aupdate_state(
                config,
                {
                    "approval_status": "rejected",
                    "pending_approval_id": None,
                    "next_agent": "FINISH",
                },
                as_node="supervisor",
            )
        except Exception as e:
            logger.error(
                "Graph state update failed during rejection; manual reconciliation required "
                "(approval_id=%s thread_id=%s stage=aupdate_state_rejected): %s",
                req.approval_id,
                full_thread_id,
                e,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Resuming agent execution failed.",
            )
        return {"status": "resolved", "action": "rejected"}

    # 5. Approved / Modified path: update state as JobAgent -> capture pre-state -> resume -> verify
    # Once aupdate_state() is called, do NOT roll back to 'pending' on any exception.
    try:
        await graph.aupdate_state(
            config,
            {
                "approval_status": req.action,
                "approval_draft": draft_content,
                "pending_approval_id": None,
                "next_agent": "supervisor",
            },
            as_node="JobAgent",
        )
    except Exception as e:
        logger.error(
            "Graph state update failed; approval left non-pending for manual reconciliation "
            "(approval_id=%s thread_id=%s stage=aupdate_state_exception): %s",
            req.approval_id,
            full_thread_id,
            e,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Resuming agent execution failed.",
        )

    try:
        pre_state = await graph.aget_state(config)
        pre_checkpoint_id, pre_msg_ids, pre_msg_count = _collect_msg_snapshot(pre_state)
        state_update = await graph.ainvoke(None, config)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Graph resumption failed; approval left non-pending for manual reconciliation "
            "(approval_id=%s thread_id=%s stage=ainvoke_exception): %s",
            req.approval_id,
            full_thread_id,
            e,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Resuming agent execution failed.",
        )

    # 6. Verify completion (new checkpoint_id, next == (), and expected approval state)
    try:
        state_after = await graph.aget_state(config)
        post_checkpoint_id, _, _ = _collect_msg_snapshot(state_after)
        after_values = getattr(state_after, "values", None) or {}
        after_messages = after_values.get("messages") or (state_update or {}).get("messages") or []
        checkpoint_advanced = (
            post_checkpoint_id is not None and post_checkpoint_id != pre_checkpoint_id
        )
        reached_end = not getattr(state_after, "next", ())
        approval_state_consistent = (
            after_values.get("approval_status") == req.action
            and after_values.get("pending_approval_id") is None
        )
        if not (checkpoint_advanced and reached_end and approval_state_consistent):
            logger.error(
                "Graph completion verification failed; approval left non-pending for manual reconciliation "
                "(approval_id=%s thread_id=%s stage=completion_verification_failed "
                "checkpoint_advanced=%s reached_end=%s approval_state_consistent=%s)",
                req.approval_id,
                full_thread_id,
                checkpoint_advanced,
                reached_end,
                approval_state_consistent,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Resuming agent execution failed.",
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "Error verifying graph completion; approval left non-pending for manual reconciliation "
            "(approval_id=%s thread_id=%s stage=completion_verification_failed): %s",
            req.approval_id,
            full_thread_id,
            e,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Resuming agent execution failed.",
        )

    # 7. Stage D: post-execution conversation logging is best-effort; never revert approval status
    messages = (state_update or {}).get("messages") or after_messages
    if messages:
        last_msg = messages[-1]
        sender = getattr(last_msg, "name", "assistant") or "assistant"
        content = last_msg.content
        try:
            db.table("agent_conversations").insert({
                "user_id": user_id,
                "thread_id": full_thread_id,
                "sender": sender,
                "content": content,
            }).execute()
        except Exception as log_err:
            logger.error(
                "Post-execution conversation log insert failed (approval_id=%s thread_id=%s stage=post_execution_log): %s",
                req.approval_id,
                full_thread_id,
                log_err,
            )

        return {
            "message": content,
            "sender": sender,
            "status": "resolved",
            "action": req.action,
        }

    return {"status": "resolved", "action": req.action}


@router.get("/history")
async def get_chat_history(thread_id: str, user: Dict[str, Any] = Depends(get_current_user)):
    """Retrieves all conversation records for a given user thread."""
    user_id = user["user_id"]
    full_thread_id = f"{user_id}:{thread_id}"
    db = get_supabase_admin()
    
    res = db.table("agent_conversations") \
        .select("*") \
        .eq("user_id", user_id) \
        .eq("thread_id", full_thread_id) \
        .order("created_at", desc=False) \
        .execute()
        
    return res.data


@router.get("/approvals")
async def get_pending_approvals(user: Dict[str, Any] = Depends(get_current_user)):
    """Retrieves all pending human-in-the-loop approvals for the active user."""
    user_id = user["user_id"]
    db = get_supabase_admin()
    
    res = db.table("agent_approvals") \
        .select("*") \
        .eq("user_id", user_id) \
        .eq("status", "pending") \
        .order("created_at", desc=True) \
        .execute()
        
    return res.data
