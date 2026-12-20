import importlib
import json
import sys
import types
import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import APIRouter, HTTPException


class _FakeBaseMessage:
    def __init__(self, content="", name=None, id=None):
        self.content = content
        self.name = name
        self.id = id


class _FakeAIMessage(_FakeBaseMessage):
    pass


class _FakeHumanMessage(_FakeBaseMessage):
    pass


class _FakeSystemMessage(_FakeBaseMessage):
    pass


class _FakeToolMessage(_FakeBaseMessage):
    def __init__(self, content="", tool_call_id=None, name=None):
        super().__init__(content=content, name=name)
        self.tool_call_id = tool_call_id


class _FakeStateGraph:
    def __init__(self, state_cls):
        self.nodes = {}
        self.edges = []
        self.conditional_edges = []

    def add_node(self, name, fn):
        self.nodes[name] = fn

    def add_edge(self, src, dst):
        self.edges.append((src, dst))

    def add_conditional_edges(self, src, fn, mapping):
        self.conditional_edges.append((src, fn, mapping))

    def compile(self, checkpointer=None):
        return SimpleNamespace(checkpointer=checkpointer, graph=self)


class _FakeToolObj:
    def __init__(self, fn):
        self._fn = fn
        self.name = fn.__name__
        import inspect
        if inspect.iscoroutinefunction(fn):
            self.coroutine = fn
            self.func = None
        else:
            self.coroutine = None
            self.func = fn

    async def ainvoke(self, args):
        return await self._fn(**args)

    def invoke(self, args):
        return self._fn(**args)


def _install_langchain_stubs():
    """Install minimal stubs for langchain/langgraph to bypass Python 3.12.13 pydantic.v1/langsmith bug."""
    stubs = {}

    lc_core = types.ModuleType("langchain_core")
    lc_messages = types.ModuleType("langchain_core.messages")
    lc_messages.BaseMessage = _FakeBaseMessage
    lc_messages.AIMessage = _FakeAIMessage
    lc_messages.HumanMessage = _FakeHumanMessage
    lc_messages.SystemMessage = _FakeSystemMessage
    lc_messages.ToolMessage = _FakeToolMessage
    lc_tools = types.ModuleType("langchain_core.tools")
    lc_tools.tool = lambda fn: _FakeToolObj(fn)
    lc_runnables = types.ModuleType("langchain_core.runnables")
    lc_runnables.RunnableConfig = dict
    lc_core.messages = lc_messages
    lc_core.tools = lc_tools
    lc_core.runnables = lc_runnables

    lg = types.ModuleType("langgraph")
    lg_graph = types.ModuleType("langgraph.graph")
    lg_graph.StateGraph = _FakeStateGraph
    lg_graph.START = "__start__"
    lg_graph.END = "__end__"
    lg_msg = types.ModuleType("langgraph.graph.message")
    lg_msg.add_messages = lambda a, b: list(a) + list(b)
    lg_graph.message = lg_msg
    lg.graph = lg_graph

    lg_cp = types.ModuleType("langgraph.checkpoint")
    lg_cp_base = types.ModuleType("langgraph.checkpoint.base")
    lg_cp_base.BaseCheckpointSaver = object
    lg_cp_base.Checkpoint = dict
    lg_cp_base.CheckpointMetadata = dict
    lg_cp_base.CheckpointTuple = tuple
    lg_cp.base = lg_cp_base
    lg.checkpoint = lg_cp

    lc_google = types.ModuleType("langchain_google_genai")
    lc_google.ChatGoogleGenerativeAI = MagicMock
    lc_groq = types.ModuleType("langchain_groq")
    lc_groq.ChatGroq = MagicMock
    lc_openai = types.ModuleType("langchain_openai")
    lc_openai.ChatOpenAI = MagicMock

    stubs.update({
        "langchain_core": lc_core,
        "langchain_core.messages": lc_messages,
        "langchain_core.tools": lc_tools,
        "langchain_core.runnables": lc_runnables,
        "langgraph": lg,
        "langgraph.graph": lg_graph,
        "langgraph.graph.message": lg_msg,
        "langgraph.checkpoint": lg_cp,
        "langgraph.checkpoint.base": lg_cp_base,
        "langchain_google_genai": lc_google,
        "langchain_groq": lc_groq,
        "langchain_openai": lc_openai,
    })

    saved = {}
    for name, mod in stubs.items():
        saved[name] = (name in sys.modules, sys.modules.get(name))
        sys.modules[name] = mod
    return saved


def _restore_modules(saved):
    for name, (existed, prev) in saved.items():
        if existed:
            sys.modules[name] = prev
        else:
            sys.modules.pop(name, None)


_SAVED = _install_langchain_stubs()
try:
    agent_tools = importlib.import_module("services.agentic.tools")
    agent_memory = importlib.import_module("services.agentic.memory")
    agent_nodes = importlib.import_module("services.agentic.agents")
    agent_supervisor = importlib.import_module("services.agentic.supervisor")
    agent_router = importlib.import_module("routers.agent")
finally:
    _restore_modules(_SAVED)


def _make_db(handlers=None):
    calls = []
    handlers = handlers or {}

    class _QueryStub:
        def __init__(self, table):
            self.table = table
            self.op = None
            self.payload = None
            self.filters = {}
            self.selected = None

        def select(self, cols):
            self.op = "select"
            self.selected = cols
            calls.append((self.table, "select", cols, self.filters))
            return self

        def insert(self, payload):
            self.op = "insert"
            self.payload = payload
            calls.append((self.table, "insert", payload, self.filters))
            return self

        def update(self, payload):
            self.op = "update"
            self.payload = payload
            calls.append((self.table, "update", payload, self.filters))
            return self

        def eq(self, col, val):
            self.filters[col] = val
            return self

        def order(self, *args, **kwargs):
            return self

        def limit(self, *args, **kwargs):
            return self

        def single(self):
            return self

        def execute(self):
            handler = handlers.get((self.table, self.op))
            if callable(handler):
                return handler(self)
            return SimpleNamespace(data=[])

    db = MagicMock()
    db.table.side_effect = lambda name: _QueryStub(name)
    return db, calls


def _make_state(checkpoint_id="cp-1", next_nodes=(), messages=None, approval_status=None, pending_approval_id=None):
    return SimpleNamespace(
        config={"configurable": {"checkpoint_id": checkpoint_id}},
        next=next_nodes,
        values={
            "messages": messages or [],
            "approval_status": approval_status,
            "pending_approval_id": pending_approval_id,
        },
    )


class TestBC006AgentRouterPrefix(unittest.TestCase):
    def test_agent_router_has_no_duplicate_prefix(self):
        self.assertEqual(agent_router.router.prefix, "")
        paths = {route.path for route in agent_router.router.routes}
        self.assertTrue({"/chat", "/approve", "/history", "/approvals"}.issubset(paths))


class TestBC007ATSScoreTupleUnpacking(unittest.IsolatedAsyncioTestCase):
    async def test_ats_score_tool_unpacks_seven_tuple(self):
        seven_tuple = (
            84.5,
            {"formatting": 90.0},
            ["Add metrics"],
            80.0,
            {"clarity": 85.0},
            {"missing": []},
            [],
        )
        with patch.object(agent_tools, "compute_ats_score", new=AsyncMock(return_value=seven_tuple)):
            out = await agent_tools.ats_score_tool._fn(resume_text="Summary\nBuilt APIs")
        data = json.loads(out)
        self.assertEqual(data["score"], 84.5)
        self.assertEqual(data["breakdown"], {"formatting": 90.0})
        self.assertEqual(data["feedback"], ["Add metrics"])


class TestBC008AgentMemoryColumns(unittest.IsolatedAsyncioTestCase):
    async def test_load_user_context_uses_schema_verified_columns(self):
        def _github_select(q):
            return SimpleNamespace(data=[{"gpi_score": 77.5}])

        def _job_select(q):
            return SimpleNamespace(data=[{"jd_text": "Senior Python Developer"}])

        db, calls = _make_db({
            ("github_analyses", "select"): _github_select,
            ("job_matches", "select"): _job_select,
        })
        ctx = await agent_memory.load_user_context(db, "user-1")
        self.assertEqual(ctx["github_gpi"], 77.5)
        self.assertEqual(ctx["job_description"], "Senior Python Developer")

        gh_selects = [c[2] for c in calls if c[0] == "github_analyses" and c[1] == "select"]
        jm_selects = [c[2] for c in calls if c[0] == "job_matches" and c[1] == "select"]
        self.assertEqual(gh_selects, ["gpi_score"])
        self.assertEqual(jm_selects, ["jd_text"])


class TestBC009AsyncToolDetection(unittest.IsolatedAsyncioTestCase):
    async def test_is_async_tool_distinguishes_sync_and_async_without_is_coroutine(self):
        async def _async_fn(x: int) -> str:
            return f"async:{x}"

        def _sync_fn(x: int) -> str:
            return f"sync:{x}"

        async_tool = _FakeToolObj(_async_fn)
        sync_tool = _FakeToolObj(_sync_fn)

        self.assertFalse(hasattr(async_tool, "is_coroutine"))
        self.assertTrue(agent_nodes._is_async_tool(async_tool))
        self.assertFalse(agent_nodes._is_async_tool(sync_tool))

        llm_response_1 = SimpleNamespace(
            tool_calls=[
                {"name": "_async_fn", "args": {"x": 1}, "id": "c1"},
                {"name": "_sync_fn", "args": {"x": 2}, "id": "c2"},
            ]
        )
        llm_response_2 = SimpleNamespace(tool_calls=[], content="Done")
        fake_llm = MagicMock()
        fake_llm.bind_tools.return_value.ainvoke = AsyncMock(side_effect=[llm_response_1, llm_response_2])

        res = await agent_nodes.run_agent_with_tools(
            state={"messages": []},
            llm=fake_llm,
            tools=[async_tool, sync_tool],
            system_prompt="sys",
            agent_name="TestAgent",
        )
        self.assertEqual(res["_tool_results"], [("_async_fn", "async:1"), ("_sync_fn", "sync:2")])


class TestBC010HITLApprovalLifecycle(unittest.IsolatedAsyncioTestCase):
    def test_route_after_job_agent_and_route_next(self):
        self.assertEqual(
            agent_supervisor.route_after_job_agent(
                {"pending_approval_id": "ap-1", "approval_status": "pending", "next_agent": None}
            ),
            "__end__",
        )
        self.assertEqual(
            agent_supervisor.route_after_job_agent(
                {"pending_approval_id": None, "approval_status": "approved", "next_agent": "supervisor"}
            ),
            "supervisor",
        )
        self.assertEqual(agent_supervisor.route_next({"next_agent": "FINISH"}), "__end__")

    async def test_cross_user_returns_404_and_never_updates(self):
        db, calls = _make_db({("agent_approvals", "select"): lambda q: SimpleNamespace(data=[])})
        req = agent_router.ApproveRequest(approval_id="ap-1", action="approved")
        with patch.object(agent_router, "get_supabase_admin", return_value=db):
            with self.assertRaises(HTTPException) as ctx:
                await agent_router.resolve_approval(req, {"user_id": "attacker"})
        self.assertEqual(ctx.exception.status_code, 404)
        self.assertEqual([c for c in calls if c[1] == "update"], [])

    async def test_modified_without_draft_returns_400_before_claim(self):
        db, calls = _make_db({
            ("agent_approvals", "select"): lambda q: SimpleNamespace(
                data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
            )
        })
        req = agent_router.ApproveRequest(approval_id="ap-1", action="modified", modified_draft=None)
        with patch.object(agent_router, "get_supabase_admin", return_value=db):
            with self.assertRaises(HTTPException) as ctx:
                await agent_router.resolve_approval(req, {"user_id": "u1"})
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertEqual([c for c in calls if c[1] == "update"], [])

    async def test_concurrent_duplicate_claim_returns_409_without_ainvoke(self):
        db, calls = _make_db({
            ("agent_approvals", "select"): lambda q: SimpleNamespace(
                data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
            ),
            ("agent_approvals", "update"): lambda q: SimpleNamespace(data=[]),
        })
        mock_graph = MagicMock()
        req = agent_router.ApproveRequest(approval_id="ap-1", action="approved")
        with patch.object(agent_router, "get_supabase_admin", return_value=db), \
             patch.object(agent_router, "get_compiled_graph", return_value=mock_graph):
            with self.assertRaises(HTTPException) as ctx:
                await agent_router.resolve_approval(req, {"user_id": "u1"})
        self.assertEqual(ctx.exception.status_code, 409)
        claim = [c for c in calls if c[0] == "agent_approvals" and c[1] == "update"][0]
        self.assertEqual(claim[3]["status"], "pending")
        self.assertEqual(claim[3]["user_id"], "u1")
        # Ensure ISO-8601 UTC timestamp, never literal "now()"
        self.assertNotEqual(claim[2]["updated_at"], "now()")
        datetime.fromisoformat(claim[2]["updated_at"])
        mock_graph.aupdate_state.assert_not_called()

    async def test_rejected_updates_as_supervisor_and_never_calls_ainvoke(self):
        db, _ = _make_db({
            ("agent_approvals", "select"): lambda q: SimpleNamespace(
                data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
            ),
            ("agent_approvals", "update"): lambda q: SimpleNamespace(data=[{"id": "ap-1"}]),
        })
        mock_graph = MagicMock()
        mock_graph.aget_state = AsyncMock(return_value=_make_state())
        mock_graph.aupdate_state = AsyncMock()
        mock_graph.ainvoke = AsyncMock()
        req = agent_router.ApproveRequest(approval_id="ap-1", action="rejected")
        with patch.object(agent_router, "get_supabase_admin", return_value=db), \
             patch.object(agent_router, "get_compiled_graph", return_value=mock_graph):
            res = await agent_router.resolve_approval(req, {"user_id": "u1"})
        self.assertEqual(res, {"status": "resolved", "action": "rejected"})
        mock_graph.aupdate_state.assert_awaited_once()
        _, args, kwargs = mock_graph.aupdate_state.mock_calls[0]
        self.assertEqual(kwargs["as_node"], "supervisor")
        self.assertEqual(args[1]["next_agent"], "FINISH")
        mock_graph.ainvoke.assert_not_awaited()

    async def test_approved_resumes_and_verifies_completion_without_new_ai_message(self):
        db, _ = _make_db({
            ("agent_approvals", "select"): lambda q: SimpleNamespace(
                data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
            ),
            ("agent_approvals", "update"): lambda q: SimpleNamespace(data=[{"id": "ap-1"}]),
        })
        pre_msg = _FakeAIMessage(content="Draft ready", name="JobAgent", id="m1")
        mock_graph = MagicMock()
        # supervisor_node returns {"next_agent": "FINISH"} with no new AIMessage appended
        mock_graph.aget_state = AsyncMock(side_effect=[
            _make_state("cp-0", ("__end__",), [pre_msg], approval_status="pending", pending_approval_id="ap-1"),
            _make_state("cp-1", ("supervisor",), [pre_msg], approval_status="approved", pending_approval_id=None),
            _make_state("cp-2", (), [pre_msg], approval_status="approved", pending_approval_id=None),
        ])
        mock_graph.aupdate_state = AsyncMock()
        mock_graph.ainvoke = AsyncMock(return_value={"messages": [pre_msg], "next_agent": "FINISH"})
        req = agent_router.ApproveRequest(approval_id="ap-1", action="approved")
        with patch.object(agent_router, "get_supabase_admin", return_value=db), \
             patch.object(agent_router, "get_compiled_graph", return_value=mock_graph):
            res = await agent_router.resolve_approval(req, {"user_id": "u1"})
        self.assertEqual(res["status"], "resolved")
        self.assertEqual(res["action"], "approved")
        self.assertEqual(mock_graph.aupdate_state.call_args.kwargs["as_node"], "JobAgent")
        mock_graph.ainvoke.assert_awaited_once_with(None, {"configurable": {"thread_id": "u1:t1"}})

    async def test_modified_resumes_and_verifies_completion_without_new_ai_message(self):
        db, _ = _make_db({
            ("agent_approvals", "select"): lambda q: SimpleNamespace(
                data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
            ),
            ("agent_approvals", "update"): lambda q: SimpleNamespace(data=[{"id": "ap-1"}]),
        })
        pre_msg = _FakeAIMessage(content="Draft ready", name="JobAgent", id="m1")
        mock_graph = MagicMock()
        mock_graph.aget_state = AsyncMock(side_effect=[
            _make_state("cp-0", ("__end__",), [pre_msg], approval_status="pending", pending_approval_id="ap-1"),
            _make_state("cp-1", ("supervisor",), [pre_msg], approval_status="modified", pending_approval_id=None),
            _make_state("cp-2", (), [pre_msg], approval_status="modified", pending_approval_id=None),
        ])
        mock_graph.aupdate_state = AsyncMock()
        mock_graph.ainvoke = AsyncMock(return_value={"messages": [pre_msg], "next_agent": "FINISH"})
        req = agent_router.ApproveRequest(
            approval_id="ap-1",
            action="modified",
            modified_draft={"cold_email": "updated"},
        )
        with patch.object(agent_router, "get_supabase_admin", return_value=db), \
             patch.object(agent_router, "get_compiled_graph", return_value=mock_graph):
            res = await agent_router.resolve_approval(req, {"user_id": "u1"})
        self.assertEqual(res["status"], "resolved")
        self.assertEqual(res["action"], "modified")
        self.assertEqual(mock_graph.aupdate_state.call_args.kwargs["as_node"], "JobAgent")
        mock_graph.ainvoke.assert_awaited_once_with(None, {"configurable": {"thread_id": "u1:t1"}})

    async def test_pre_mutation_failure_rolls_back_to_pending(self):
        db, calls = _make_db({
            ("agent_approvals", "select"): lambda q: SimpleNamespace(
                data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
            ),
            ("agent_approvals", "update"): lambda q: SimpleNamespace(data=[{"id": "ap-1"}]),
        })
        req = agent_router.ApproveRequest(approval_id="ap-1", action="approved")
        with patch.object(agent_router, "get_supabase_admin", return_value=db), \
             patch.object(agent_router, "get_compiled_graph", side_effect=RuntimeError("graph init boom")):
            with self.assertRaises(HTTPException) as ctx:
                await agent_router.resolve_approval(req, {"user_id": "u1"})
        self.assertEqual(ctx.exception.status_code, 500)
        self.assertEqual(ctx.exception.detail, "Resuming agent execution failed.")
        updates = [c for c in calls if c[0] == "agent_approvals" and c[1] == "update"]
        self.assertEqual(len(updates), 2)
        self.assertEqual(updates[1][2]["status"], "pending")
        self.assertEqual(updates[1][3]["updated_at"], updates[0][2]["updated_at"])

    async def test_pre_mutation_rollback_failure_logs_diagnostic_context_and_masks_error(self):
        update_count = {"n": 0}

        def _update_handler(q):
            update_count["n"] += 1
            if update_count["n"] == 1:
                return SimpleNamespace(data=[{"id": "ap-1"}])
            raise RuntimeError("secret-rollback-db-error")

        db, _ = _make_db({
            ("agent_approvals", "select"): lambda q: SimpleNamespace(
                data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
            ),
            ("agent_approvals", "update"): _update_handler,
        })
        req = agent_router.ApproveRequest(approval_id="ap-1", action="approved")
        with patch.object(agent_router, "get_supabase_admin", return_value=db), \
             patch.object(agent_router, "get_compiled_graph", side_effect=RuntimeError("graph init boom")), \
             self.assertLogs("routers.agent", level="ERROR") as logs:
            with self.assertRaises(HTTPException) as ctx:
                await agent_router.resolve_approval(req, {"user_id": "u1"})

        self.assertEqual(ctx.exception.status_code, 500)
        self.assertEqual(ctx.exception.detail, "Resuming agent execution failed.")
        self.assertNotIn("secret-rollback-db-error", ctx.exception.detail)
        joined = "\n".join(logs.output)
        self.assertIn("Approval rollback failed", joined)
        self.assertIn("approval_id=ap-1", joined)
        self.assertIn("thread_id=u1:t1", joined)
        self.assertIn("stage=pre_mutation", joined)

    async def test_aupdate_state_failure_does_not_roll_back_to_pending(self):
        db, calls = _make_db({
            ("agent_approvals", "select"): lambda q: SimpleNamespace(
                data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
            ),
            ("agent_approvals", "update"): lambda q: SimpleNamespace(data=[{"id": "ap-1"}]),
        })
        mock_graph = MagicMock()
        mock_graph.aget_state = AsyncMock(return_value=_make_state())
        mock_graph.aupdate_state = AsyncMock(side_effect=RuntimeError("uncertain checkpoint write"))
        req = agent_router.ApproveRequest(approval_id="ap-1", action="approved")
        with patch.object(agent_router, "get_supabase_admin", return_value=db), \
             patch.object(agent_router, "get_compiled_graph", return_value=mock_graph):
            with self.assertRaises(HTTPException) as ctx:
                await agent_router.resolve_approval(req, {"user_id": "u1"})
        self.assertEqual(ctx.exception.status_code, 500)
        updates = [c for c in calls if c[0] == "agent_approvals" and c[1] == "update"]
        self.assertEqual(len(updates), 1)  # No rollback after aupdate_state call!

    async def test_ainvoke_and_verification_failures_do_not_roll_back(self):
        cases = (
            ("ainvoke_error", _make_state("cp-1", ("supervisor",), approval_status="approved", pending_approval_id=None)),
            ("same_checkpoint", _make_state("cp-1", (), approval_status="approved", pending_approval_id=None)),
            ("non_terminal_next", _make_state("cp-2", ("supervisor",), approval_status="approved", pending_approval_id=None)),
            ("inconsistent_status", _make_state("cp-2", (), approval_status="pending", pending_approval_id=None)),
            ("pending_id_retained", _make_state("cp-2", (), approval_status="approved", pending_approval_id="ap-1")),
        )
        for mode, after_state in cases:
            with self.subTest(mode=mode):
                db, calls = _make_db({
                    ("agent_approvals", "select"): lambda q: SimpleNamespace(
                        data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
                    ),
                    ("agent_approvals", "update"): lambda q: SimpleNamespace(data=[{"id": "ap-1"}]),
                })
                pre_msg = _FakeAIMessage(content="Draft ready", name="JobAgent", id="m1")
                mock_graph = MagicMock()
                pre_state = _make_state("cp-1", ("supervisor",), [pre_msg], approval_status="approved", pending_approval_id=None)
                if mode == "ainvoke_error":
                    mock_graph.aget_state = AsyncMock(return_value=pre_state)
                    mock_graph.ainvoke = AsyncMock(side_effect=RuntimeError("boom"))
                else:
                    mock_graph.aget_state = AsyncMock(side_effect=[
                        _make_state("cp-0", (), [pre_msg], approval_status="pending", pending_approval_id="ap-1"),
                        pre_state,
                        after_state,
                    ])
                    mock_graph.ainvoke = AsyncMock(return_value={"messages": [pre_msg]})
                mock_graph.aupdate_state = AsyncMock()
                req = agent_router.ApproveRequest(approval_id="ap-1", action="approved")
                with patch.object(agent_router, "get_supabase_admin", return_value=db), \
                     patch.object(agent_router, "get_compiled_graph", return_value=mock_graph):
                    with self.assertRaises(HTTPException) as ctx:
                        await agent_router.resolve_approval(req, {"user_id": "u1"})
                self.assertEqual(ctx.exception.status_code, 500)
                self.assertEqual(ctx.exception.detail, "Resuming agent execution failed.")
                updates = [c for c in calls if c[0] == "agent_approvals" and c[1] == "update"]
                self.assertEqual(len(updates), 1)

    async def test_post_execution_log_failure_still_returns_resolved(self):
        def _fail_log(q):
            raise RuntimeError("conversation log down")

        db, calls = _make_db({
            ("agent_approvals", "select"): lambda q: SimpleNamespace(
                data=[{"id": "ap-1", "user_id": "u1", "thread_id": "u1:t1", "draft_content": {"cold_email": "hi"}, "status": "pending"}]
            ),
            ("agent_approvals", "update"): lambda q: SimpleNamespace(data=[{"id": "ap-1"}]),
            ("agent_conversations", "insert"): _fail_log,
        })
        pre_msg = _FakeAIMessage(content="Draft ready", name="JobAgent", id="m1")
        post_msg = _FakeAIMessage(content="Confirmed", name="JobAgent", id="m2")
        mock_graph = MagicMock()
        mock_graph.aget_state = AsyncMock(side_effect=[
            _make_state("cp-0", (), [pre_msg], approval_status="pending", pending_approval_id="ap-1"),
            _make_state("cp-1", ("supervisor",), [pre_msg], approval_status="approved", pending_approval_id=None),
            _make_state("cp-2", (), [pre_msg, post_msg], approval_status="approved", pending_approval_id=None),
        ])
        mock_graph.aupdate_state = AsyncMock()
        mock_graph.ainvoke = AsyncMock(return_value={"messages": [pre_msg, post_msg]})
        req = agent_router.ApproveRequest(approval_id="ap-1", action="approved")
        with patch.object(agent_router, "get_supabase_admin", return_value=db), \
             patch.object(agent_router, "get_compiled_graph", return_value=mock_graph):
            res = await agent_router.resolve_approval(req, {"user_id": "u1"})
        self.assertEqual(res["status"], "resolved")
        updates = [c for c in calls if c[0] == "agent_approvals" and c[1] == "update"]
        self.assertEqual(len(updates), 1)


class TestBC011ErrorLeakageMasking(unittest.IsolatedAsyncioTestCase):
    async def test_chat_masks_raw_exception_and_tool_errors_mask_details(self):
        db, _ = _make_db()
        mock_graph = MagicMock()
        mock_graph.aget_state = AsyncMock(side_effect=RuntimeError("super-secret-api-key"))
        req = agent_router.ChatRequest(message="hi", thread_id="t1")
        with patch.object(agent_router, "get_supabase_admin", return_value=db), \
             patch.object(agent_router, "get_compiled_graph", return_value=mock_graph):
            with self.assertRaises(HTTPException) as ctx:
                await agent_router.chat_with_agent(req, {"user_id": "u1"})
        self.assertEqual(ctx.exception.status_code, 500)
        self.assertEqual(ctx.exception.detail, "Agent execution failed.")
        self.assertNotIn("super-secret-api-key", ctx.exception.detail)

        with patch.object(agent_tools, "compute_ats_score", new=AsyncMock(side_effect=RuntimeError("secret-boom"))):
            tool_out = await agent_tools.ats_score_tool._fn(resume_text="x")
        self.assertEqual(tool_out, "Error: Failed to compute ATS score.")
        self.assertNotIn("secret-boom", tool_out)

    async def test_remaining_six_tools_mask_raw_exception_strings(self):
        cases = [
            (
                "match_job_description",
                AsyncMock(side_effect=RuntimeError("secret-jm")),
                lambda: agent_tools.job_match_tool._fn(resume_text="r", jd_text="j"),
                "Error: Job matching failed.",
                "secret-jm",
            ),
            (
                "analyze_github_profile",
                AsyncMock(side_effect=RuntimeError("secret-gh")),
                lambda: agent_tools.github_analyze_tool._fn(username="octocat"),
                "Error: GitHub analysis failed.",
                "secret-gh",
            ),
            (
                "roadmap_engine",
                SimpleNamespace(generate_roadmap=AsyncMock(side_effect=RuntimeError("secret-rm"))),
                lambda: agent_tools.roadmap_generation_tool._fn(
                    resume_text="r", github_username="u", target_role="dev", user_id="u1"
                ),
                "Error: Roadmap generation failed.",
                "secret-rm",
            ),
            (
                "evaluate_answer",
                AsyncMock(side_effect=RuntimeError("secret-ie")),
                lambda: agent_tools.interview_evaluation_tool._fn(
                    question_id="q1", question="q", answer="a", category="technical", expected_topics=[]
                ),
                "Error: Interview evaluation failed.",
                "secret-ie",
            ),
            (
                "generate_questions",
                AsyncMock(side_effect=RuntimeError("secret-iq")),
                lambda: agent_tools.interview_question_tool._fn(
                    resume_context="r", target_role="dev", difficulty="easy", experience_level="junior", interview_type="mixed"
                ),
                "Error: Question generation failed.",
                "secret-iq",
            ),
            (
                "generate_outreach_drafts",
                AsyncMock(side_effect=RuntimeError("secret-od")),
                lambda: agent_tools.outreach_draft_tool._fn(user_id="u1", match_id="m1"),
                "Error: Outreach draft generation failed.",
                "secret-od",
            ),
        ]
        db, _ = _make_db({("github_analyses", "select"): lambda q: SimpleNamespace(data=[])})
        for attr, replacement, call_fn, expected, secret in cases:
            with self.subTest(tool=attr):
                with patch.object(agent_tools, attr, replacement), \
                     patch.object(agent_tools, "get_supabase_admin", return_value=db):
                    out = await call_fn()
                self.assertEqual(out, expected)
                self.assertNotIn(secret, out)

    async def test_run_agent_with_tools_masks_tool_exception(self):
        async def _boom_tool(x: int) -> str:
            raise RuntimeError("secret-tool-exception")

        boom_tool = _FakeToolObj(_boom_tool)
        llm_r1 = SimpleNamespace(tool_calls=[{"name": "_boom_tool", "args": {"x": 1}, "id": "c1"}])
        llm_r2 = SimpleNamespace(tool_calls=[], content="Done")
        fake_llm = MagicMock()
        fake_llm.bind_tools.return_value.ainvoke = AsyncMock(side_effect=[llm_r1, llm_r2])

        res = await agent_nodes.run_agent_with_tools(
            state={"messages": []},
            llm=fake_llm,
            tools=[boom_tool],
            system_prompt="sys",
            agent_name="TestAgent",
        )
        self.assertEqual(res["_tool_results"], [("_boom_tool", "Error: Tool execution failed.")])
        self.assertNotIn("secret-tool-exception", res["_tool_results"][0][1])


if __name__ == "__main__":
    unittest.main()
