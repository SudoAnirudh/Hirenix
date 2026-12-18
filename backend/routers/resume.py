import logging
import uuid
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from dependencies import get_current_user, get_supabase_admin
from services.resume_parser import parse_resume
from services.ats_scorer import compute_ats_score
from models.resume import ResumeUploadResponse, ResumeGetResponse
from utils.file_validation import MAX_PDF_SIZE_BYTES, read_bounded_upload, validate_pdf_bytes
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger("hirenix.resume")
router = APIRouter()
MAX_RESUME_SIZE_BYTES = MAX_PDF_SIZE_BYTES
SIGNED_URL_TTL_SECONDS = 3600


def _extract_signed_url(res: object) -> Optional[str]:
    if isinstance(res, dict):
        return res.get("signedURL") or res.get("signedUrl")
    data = getattr(res, "data", None)
    if isinstance(data, dict):
        return data.get("signedURL") or data.get("signedUrl")
    return getattr(res, "signed_url", None) or getattr(res, "signedURL", None)


def _is_not_found_storage_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    status_code = getattr(exc, "status_code", None) or getattr(exc, "status", None)
    return status_code == 404 or "not found" in msg or "object not found" in msg


def _create_signed_url_for_user(
    db, user_id: str, resume_id: str, *, include_legacy: bool = False
) -> str:
    """
    Generate a short-lived signed URL from the private 'resumes' bucket.
    Only deterministic paths owned by user_id are ever queried.
    """
    candidate_paths = [f"{user_id}/{resume_id}.pdf"]
    if include_legacy:
        candidate_paths.append(f"resumes/{user_id}/{resume_id}.pdf")

    for path in candidate_paths:
        # Defense-in-depth ownership check on resolved object path
        if not (path.startswith(f"{user_id}/") or path.startswith(f"resumes/{user_id}/")):
            raise HTTPException(status_code=403, detail="Access denied.")
        try:
            signed_res = db.storage.from_("resumes").create_signed_url(
                path, SIGNED_URL_TTL_SECONDS
            )
            signed_url = _extract_signed_url(signed_res)
            if signed_url:
                return signed_url
        except Exception as exc:
            if _is_not_found_storage_error(exc):
                continue
            logger.error("Resume signed URL generation failed for resume_id=%s", resume_id)
            raise HTTPException(
                status_code=502, detail="Could not generate resume access URL."
            ) from exc

    if not include_legacy:
        raise HTTPException(
            status_code=502, detail="Could not generate resume access URL."
        )
    return ""


@router.post("/upload-resume", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    target_role: Optional[str] = Form(None),
    user: dict = Depends(get_current_user),
    db=Depends(get_supabase_admin),
):
    """Upload a PDF resume, parse it, score it, and store results."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        await file.close()
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    content = await read_bounded_upload(file, MAX_RESUME_SIZE_BYTES)
    validate_pdf_bytes(content, file.filename)

    resume_id = str(uuid.uuid4())

    # Upload raw file to private 'resumes' bucket under the authenticated user's UID folder
    storage_path = f"{user['user_id']}/{resume_id}.pdf"
    try:
        db.storage.from_("resumes").upload(
            storage_path, content, {"content-type": "application/pdf"}
        )
    except Exception as exc:
        logger.error("Resume storage upload failed for resume_id=%s", resume_id)
        raise HTTPException(
            status_code=502, detail="Could not store resume file."
        ) from exc

    file_url = _create_signed_url_for_user(
        db, user["user_id"], resume_id, include_legacy=False
    )

    # Parse resume with layout-aware markdown and LLM JSON schema
    sections, raw_text, parsed_schema = await parse_resume(content)
    if len(raw_text.strip()) < 40:
        raise HTTPException(
            status_code=422,
            detail="Could not extract readable text from this PDF. Please upload a text-based PDF (not an image scan).",
        )

    # Next-Gen Enterprise ATS scoring
    (
        ats_score,
        ats_breakdown,
        feedback,
        xyz_score,
        multi_aspect_scores,
        gap_analysis,
        synthetic_bullet_rewrites,
    ) = await compute_ats_score(sections, raw_text, schema=parsed_schema, target_role=target_role)

    # Persist to DB
    now = datetime.now(timezone.utc)
    db.table("resumes").insert(
        {
            "id": resume_id,
            "user_id": user["user_id"],
            "file_name": file.filename,
            "file_url": file_url,
            "raw_text": raw_text,
            "ats_score": ats_score,
            "ats_breakdown": ats_breakdown,
            "feedback": feedback,
            "created_at": now.isoformat(),
        }
    ).execute()

    if sections:
        sections_data = [
            {
                "id": str(uuid.uuid4()),
                "resume_id": resume_id,
                "section_type": section.section_type,
                "content": section.content,
            }
            for section in sections
        ]
        db.table("resume_sections").insert(sections_data).execute()

    return ResumeUploadResponse(
        resume_id=resume_id,
        user_id=user["user_id"],
        file_url=file_url,
        raw_text_preview=raw_text[:500],
        sections=sections,
        ats_score=ats_score,
        ats_breakdown=ats_breakdown,
        feedback=feedback,
        created_at=now,
        xyz_score=xyz_score,
        multi_aspect_scores=multi_aspect_scores,
        gap_analysis=gap_analysis,
        synthetic_bullet_rewrites=synthetic_bullet_rewrites,
    )


@router.get("/latest", response_model=Optional[ResumeGetResponse])
async def get_latest_resume(
    user: dict = Depends(get_current_user),
    db=Depends(get_supabase_admin),
):
    """Fetch user's latest analyzed resume."""
    r = (
        db.table("resumes")
        .select("*")
        .eq("user_id", user["user_id"])
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    if not r.data:
        return None
    latest = r.data[0]
    resume_id = latest["id"]
    sections_r = (
        db.table("resume_sections").select("*").eq("resume_id", resume_id).execute()
    )
    from models.resume import ResumeSection

    sections = [
        ResumeSection(section_type=s["section_type"], content=s["content"])
        for s in (sections_r.data or [])
    ]
    ats_breakdown = latest.get("ats_breakdown") or {}
    xyz_score = ats_breakdown.get("xyz_bullet_quality", 0.0)

    multi_aspect_scores = {
        "skills_vector_sim": ats_breakdown.get("skills_vector_sim", 0.0),
        "experience_vector_sim": ats_breakdown.get("experience_vector_sim", 0.0),
        "overall_context_sim": ats_breakdown.get("overall_context_sim", 0.0),
        "combined_multi_aspect_score": ats_breakdown.get("combined_multi_aspect_score", 0.0),
    }

    signed_url = _create_signed_url_for_user(
        db, user["user_id"], resume_id, include_legacy=True
    )

    return ResumeGetResponse(
        resume_id=resume_id,
        file_url=signed_url,
        ats_score=latest["ats_score"],
        ats_breakdown=ats_breakdown,
        sections=sections,
        feedback=latest.get("feedback") or [],
        created_at=latest["created_at"],
        xyz_score=xyz_score,
        multi_aspect_scores=multi_aspect_scores,
        gap_analysis=latest.get("feedback") or [],
        synthetic_bullet_rewrites=[],
    )


@router.get("/{resume_id}", response_model=ResumeGetResponse)
async def get_resume(
    resume_id: str,
    user: dict = Depends(get_current_user),
    db=Depends(get_supabase_admin),
):
    """Fetch a previously analyzed resume by ID."""
    r = (
        db.table("resumes")
        .select("*")
        .eq("id", resume_id)
        .eq("user_id", user["user_id"])
        .single()
        .execute()
    )
    if not r.data:
        raise HTTPException(status_code=404, detail="Resume not found.")
    sections_r = (
        db.table("resume_sections").select("*").eq("resume_id", resume_id).execute()
    )
    from models.resume import ResumeSection

    sections = [
        ResumeSection(section_type=s["section_type"], content=s["content"])
        for s in (sections_r.data or [])
    ]
    ats_breakdown = r.data.get("ats_breakdown") or {}
    xyz_score = ats_breakdown.get("xyz_bullet_quality", 0.0)

    multi_aspect_scores = {
        "skills_vector_sim": ats_breakdown.get("skills_vector_sim", 0.0),
        "experience_vector_sim": ats_breakdown.get("experience_vector_sim", 0.0),
        "overall_context_sim": ats_breakdown.get("overall_context_sim", 0.0),
        "combined_multi_aspect_score": ats_breakdown.get("combined_multi_aspect_score", 0.0),
    }

    signed_url = _create_signed_url_for_user(
        db, user["user_id"], resume_id, include_legacy=True
    )

    return ResumeGetResponse(
        resume_id=resume_id,
        file_url=signed_url,
        ats_score=r.data["ats_score"],
        ats_breakdown=ats_breakdown,
        sections=sections,
        feedback=r.data.get("feedback") or [],
        created_at=r.data["created_at"],
        xyz_score=xyz_score,
        multi_aspect_scores=multi_aspect_scores,
        gap_analysis=r.data.get("feedback") or [],
        synthetic_bullet_rewrites=[],
    )

