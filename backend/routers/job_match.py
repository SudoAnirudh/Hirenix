import uuid
import asyncio
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from typing import Optional
from dependencies import get_current_user, get_supabase_admin
from services.jd_matcher import match_job_description
from services.job_scraper import scrape_jobs
from services.resume_parser import parse_resume
from services.embedding_engine import compare_texts, get_embedding
from services.job_suggester import generate_job_suggestions
from models.analysis import (
    JobMatchRequest,
    JobMatchResponse,
    JobScrapeRequest,
    JobScrapeResponse,
    JobSuggestionResponse,
    OutreachDraftsRequest,
    OutreachDraftsResponse,
)
from services.outreach_service import generate_outreach_drafts
from utils.pdf_extractor import extract_pdf_text
from utils.file_validation import (
    MAX_JD_FILE_SIZE_BYTES,
    MAX_PDF_SIZE_BYTES,
    read_bounded_upload,
    validate_jd_file,
    validate_jd_filename,
    validate_pdf_bytes,
)

router = APIRouter()

@router.post("/match-job", response_model=JobMatchResponse)
async def match_job(
    payload: JobMatchRequest,
    user: dict = Depends(get_current_user),
    db=Depends(get_supabase_admin),
):
    """Compare a resume against a job description and return match score + skill gaps."""
    # Fetch resume text
    actual_resume_id = payload.resume_id
    if payload.resume_id == "default":
        r = (
            db.table("resumes")
            .select("id, raw_text")
            .eq("user_id", user["user_id"])
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if not r.data:
            raise HTTPException(status_code=404, detail="No resumes found for this user.")
        resume_text = r.data[0]["raw_text"]
        actual_resume_id = r.data[0]["id"]
    else:
        r = (
            db.table("resumes")
            .select("raw_text")
            .eq("id", payload.resume_id)
            .eq("user_id", user["user_id"])
            .single()
            .execute()
        )
        if not r.data:
            raise HTTPException(status_code=404, detail="Resume not found.")
        resume_text = r.data["raw_text"]

    result = await match_job_description(
        resume_text, payload.jd_text, payload.target_role
    )

    match_id = str(uuid.uuid4())
    db.table("job_matches").insert(
        {
            "id": match_id,
            "resume_id": actual_resume_id,
            "user_id": user["user_id"],
            "target_role": payload.target_role or "Role",
            "jd_text": payload.jd_text[:3000],
            "match_score": result.match_score,
            "semantic_similarity": result.semantic_similarity,
            "skill_gap": result.skill_gap.model_dump(),
            "recommendations": result.recommendations,
            "metadata": {
                "technical_score": result.technical_score,
                "experience_score": result.experience_score,
                "soft_skills_score": result.soft_skills_score,
                "keyword_heatmap": result.keyword_heatmap,
                "bridge_advice": result.bridge_advice
            }
        }
    ).execute()

    # Note: Returning JobMatchResponse directly
    return result.model_copy(update={"match_id": match_id, "resume_id": payload.resume_id})

@router.post("/match-job-upload", response_model=JobMatchResponse)
async def match_job_upload(
    resume_file: UploadFile = File(...),
    jd_text: Optional[str] = Form(None),
    target_role: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None),
    user: dict = Depends(get_current_user),
    db=Depends(get_supabase_admin),
):
    """Compare an uploaded resume (PDF) against job description (text or file) and return match results."""
    # 1. Validate and Parse Resume
    if not resume_file.filename or not resume_file.filename.lower().endswith(".pdf"):
        await resume_file.close()
        if jd_file:
            await jd_file.close()
        raise HTTPException(status_code=400, detail="Resume must be a PDF.")

    resume_content = await read_bounded_upload(resume_file, MAX_PDF_SIZE_BYTES)
    validate_pdf_bytes(resume_content, resume_file.filename)

    _, resume_text, _ = await parse_resume(resume_content)
    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from resume.")

    # 2. Extract JD Text
    final_jd_text = jd_text or ""
    if jd_file:
        try:
            jd_ext = validate_jd_filename(jd_file.filename)
        except HTTPException:
            await jd_file.close()
            raise
        jd_content = await read_bounded_upload(jd_file, MAX_JD_FILE_SIZE_BYTES)
        kind, decoded_text = validate_jd_file(jd_content, jd_ext, jd_file.filename)
        final_jd_text = (
            extract_pdf_text(jd_content) if kind == "pdf" else decoded_text
        )
    
    if not final_jd_text.strip():
        raise HTTPException(status_code=400, detail="Job description text or file is required.")

    # 3. Match
    result = await match_job_description(
        resume_text, final_jd_text, target_role
    )

    match_id = str(uuid.uuid4())
    # Save the match (optional link to resume_id="upload")
    db.table("job_matches").insert(
        {
            "id": match_id,
            "resume_id": None, # Nullable UUID to support direct upload
            "user_id": user["user_id"],
            "target_role": target_role or "Role",
            "jd_text": final_jd_text[:3000],
            "match_score": result.match_score,
            "semantic_similarity": result.semantic_similarity,
            "skill_gap": result.skill_gap.model_dump(),
            "recommendations": result.recommendations,
            "metadata": {
                "technical_score": result.technical_score,
                "experience_score": result.experience_score,
                "soft_skills_score": result.soft_skills_score,
                "keyword_heatmap": result.keyword_heatmap,
                "bridge_advice": result.bridge_advice
            }
        }
    ).execute()

    return result.model_copy(update={"match_id": match_id, "resume_id": "upload"})

@router.post("/scrape-jobs", response_model=JobScrapeResponse)
async def scrape_jobs_for_fields(
    payload: JobScrapeRequest,
    user: dict = Depends(get_current_user),
    db=Depends(get_supabase_admin),
):
    """Scrape job listings and automatically calculate a 'Quick Match' score against the user's latest resume."""
    fields = [f.strip() for f in payload.fields if f and f.strip()]
    if not fields:
        raise HTTPException(status_code=400, detail="At least one field is required.")

    # 1. Scrape jobs
    limit = max(1, min(payload.limit, 50))
    jobs = await scrape_jobs(
        fields,
        payload.location,
        payload.remote_only,
        limit,
        payload.workplace_type or "any",
        payload.job_type or "any"
    )
    
    # 2. Fetch user's latest resume for auto-matching
    r = (
        db.table("resumes")
        .select("raw_text")
        .eq("user_id", user["user_id"])
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    
    if r.data:
        resume_text = r.data[0]["raw_text"]
        
        # Precompute the resume embedding once outside the loop to prevent N+1 computations
        resume_emb = await get_embedding(resume_text)

        # 3. Quick Match injection (Semantic Only for speed during browse)
        async def _score_job(job):
            # Job description snippet is used for speed
            score = await compare_texts(resume_text, job.description_snippet, precomputed_emb_a=resume_emb)
            job.match_score = round(score * 100, 1)
            # Generate a unique ID if missing
            if not job.id:
                job.id = str(uuid.uuid5(uuid.NAMESPACE_URL, job.apply_url))
            return job

        scored_jobs = await asyncio.gather(*[_score_job(j) for j in jobs])
        jobs = scored_jobs

    query = " ".join(fields + ([payload.location.strip()] if payload.location else []))
    return JobScrapeResponse(query=query, total=len(jobs), jobs=jobs)

@router.get("/suggestions", response_model=JobSuggestionResponse)
async def get_suggestions(
    limit: int = 6,
    user: dict = Depends(get_current_user),
    db=Depends(get_supabase_admin),
):
    """Generate personalized job suggestions based on user readiness and progress."""
    return await generate_job_suggestions(user["user_id"], db, limit)


@router.post("/outreach-drafts", response_model=OutreachDraftsResponse)
async def get_outreach_drafts(
    payload: OutreachDraftsRequest,
    user: dict = Depends(get_current_user),
    db=Depends(get_supabase_admin),
):
    """Generate high-reasoning outreach drafts (LinkedIn/Email) for a job match."""
    drafts = await generate_outreach_drafts(user["user_id"], payload.match_id, db, payload.tone)
    if not drafts:
        raise HTTPException(
            status_code=500, 
            detail="Failed to generate outreach drafts. Please try again later."
        )
    return drafts
