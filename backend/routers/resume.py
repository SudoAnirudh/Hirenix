import uuid
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from dependencies import get_current_user, get_supabase_admin
from services.resume_parser import parse_resume
from services.ats_scorer import compute_ats_score
from models.resume import ResumeUploadResponse, ResumeGetResponse
from datetime import datetime, timezone
from typing import Optional

router = APIRouter()
MAX_RESUME_SIZE_BYTES = 10 * 1024 * 1024


@router.post("/upload-resume", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    target_role: Optional[str] = Form(None),
    user: dict = Depends(get_current_user),
    db=Depends(get_supabase_admin),
):
    """Upload a PDF resume, parse it, score it, and store results."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_RESUME_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File too large. Max size is 10MB.")

    resume_id = str(uuid.uuid4())

    # Upload raw file to Supabase Storage (non-fatal if bucket doesn't exist)
    storage_path = f"resumes/{user['user_id']}/{resume_id}.pdf"
    file_url = ""
    try:
        db.storage.from_("resumes").upload(
            storage_path, content, {"content-type": "application/pdf"}
        )
        file_url = db.storage.from_("resumes").get_public_url(storage_path)
    except Exception:
        pass  # Storage bucket may not exist; ATS scoring proceeds without file URL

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

    return ResumeGetResponse(
        resume_id=resume_id,
        file_url=latest["file_url"],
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

    return ResumeGetResponse(
        resume_id=resume_id,
        file_url=r.data["file_url"],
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

