import io
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import HTTPException, UploadFile
from fastapi.security import HTTPAuthorizationCredentials

from models.resume import ResumeSection
from routers import interview, job_match, jobs_board, linkedin, resume
from utils.file_validation import MAX_AUDIO_SIZE_BYTES, MAX_JD_FILE_SIZE_BYTES, MAX_PDF_SIZE_BYTES


def _make_upload(filename: str, data: bytes, content_type: str = "application/octet-stream") -> UploadFile:
    return UploadFile(
        file=io.BytesIO(data),
        filename=filename,
        headers={"content-type": content_type},
    )


VALID_PDF = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"


class TestJobSyncSecurity(unittest.IsolatedAsyncioTestCase):
    async def test_fails_closed_when_jobs_sync_token_missing_even_if_jwt_secret_set(self):
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="my-jwt-secret")
        with patch.object(jobs_board.settings, "jobs_sync_token", None), \
             patch.object(jobs_board.settings, "jwt_secret", "my-jwt-secret"), \
             patch.dict(os.environ, {}, clear=False):
            os.environ.pop("JOBS_SYNC_TOKEN", None)
            with self.assertRaises(HTTPException) as ctx:
                await jobs_board.trigger_jobs_sync(credentials=creds, db=MagicMock())
            self.assertEqual(ctx.exception.status_code, 503)

    async def test_rejects_missing_and_invalid_credentials(self):
        with patch.object(jobs_board.settings, "jobs_sync_token", "real-sync-secret"):
            with self.assertRaises(HTTPException) as missing_ctx:
                await jobs_board.trigger_jobs_sync(credentials=None, db=MagicMock())
            self.assertEqual(missing_ctx.exception.status_code, 401)

            bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="wrong-secret")
            with self.assertRaises(HTTPException) as bad_ctx:
                await jobs_board.trigger_jobs_sync(credentials=bad_creds, db=MagicMock())
            self.assertEqual(bad_ctx.exception.status_code, 401)

    async def test_accepts_valid_jobs_sync_token(self):
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="real-sync-secret")
        with patch.object(jobs_board.settings, "jobs_sync_token", "real-sync-secret"), \
             patch("routers.jobs_board.sync_twitter_jobs", new=AsyncMock(return_value=3)):
            res = await jobs_board.trigger_jobs_sync(credentials=creds, db=MagicMock())
            self.assertEqual(res["status"], "success")
            self.assertIn("3", res["message"])


class TestPrivateResumeStorage(unittest.IsolatedAsyncioTestCase):
    def _mock_db(self, *, signed_url="https://signed.local/u1/r1.pdf?token=abc"):
        storage_bucket = MagicMock()
        storage_bucket.upload.return_value = {"Key": "ok"}
        storage_bucket.create_signed_url.return_value = {"signedURL": signed_url}
        storage_bucket.get_public_url.side_effect = AssertionError("get_public_url must not be called")

        db = MagicMock()
        db.storage.from_.return_value = storage_bucket
        db.table.return_value.insert.return_value.execute.return_value = SimpleNamespace(data=[{"id": "r1"}])
        return db, storage_bucket

    async def test_upload_stores_under_uid_folder_and_returns_signed_url(self):
        db, bucket = self._mock_db()
        user = {"user_id": "user-abc", "email": "a@b.com", "plan": "free"}
        upload = _make_upload("cv.pdf", VALID_PDF, "application/pdf")

        with patch("routers.resume.parse_resume", new=AsyncMock(return_value=(
            [ResumeSection(section_type="Experience", content="Built systems")],
            "A" * 60,
            {},
        ))), patch("routers.resume.compute_ats_score", new=AsyncMock(return_value=(
            82.0, {"xyz_bullet_quality": 80.0}, ["Good"], 80.0, {}, [], []
        ))):
            res = await resume.upload_resume(file=upload, target_role=None, user=user, db=db)

        db.storage.from_.assert_called_with("resumes")
        upload_path = bucket.upload.call_args[0][0]
        self.assertTrue(upload_path.startswith("user-abc/"))
        self.assertTrue(upload_path.endswith(".pdf"))
        bucket.create_signed_url.assert_called_once_with(upload_path, resume.SIGNED_URL_TTL_SECONDS)
        self.assertEqual(res.file_url, "https://signed.local/u1/r1.pdf?token=abc")

    async def test_upload_failure_raises_502_explicitly(self):
        db, bucket = self._mock_db()
        bucket.upload.side_effect = RuntimeError("storage offline")
        user = {"user_id": "user-abc", "email": "a@b.com", "plan": "free"}
        upload = _make_upload("cv.pdf", VALID_PDF, "application/pdf")

        with self.assertRaises(HTTPException) as ctx:
            await resume.upload_resume(file=upload, target_role=None, user=user, db=db)
        self.assertEqual(ctx.exception.status_code, 502)

    async def test_get_resume_enforces_ownership_and_supports_legacy_path(self):
        db, bucket = self._mock_db(signed_url="https://signed.local/legacy?token=xyz")
        # 1. Non-owner query returns no row -> 404 and never calls create_signed_url
        db.table.return_value.select.return_value.eq.return_value.eq.return_value.single.return_value.execute.return_value = SimpleNamespace(data=None)
        with self.assertRaises(HTTPException) as ctx:
            await resume.get_resume("res-1", user={"user_id": "other-user"}, db=db)
        self.assertEqual(ctx.exception.status_code, 404)
        bucket.create_signed_url.assert_not_called()

        # 2. Owner query falls back from {uid}/{id}.pdf (404) to legacy resumes/{uid}/{id}.pdf
        db.table.return_value.select.return_value.eq.return_value.eq.return_value.single.return_value.execute.return_value = SimpleNamespace(data={
            "id": "res-1",
            "user_id": "owner-1",
            "file_url": "https://evil.example/arbitrary/other-user/secret.pdf",
            "ats_score": 75.0,
            "ats_breakdown": {},
            "feedback": [],
            "created_at": "2026-01-01T00:00:00Z",
        })
        db.table.return_value.select.return_value.eq.return_value.execute.return_value = SimpleNamespace(data=[])
        bucket.create_signed_url.side_effect = [
            Exception("Object not found (404)"),
            {"signedURL": "https://signed.local/legacy?token=xyz"},
        ]

        res = await resume.get_resume("res-1", user={"user_id": "owner-1"}, db=db)
        self.assertEqual(res.file_url, "https://signed.local/legacy?token=xyz")
        called_paths = [c[0][0] for c in bucket.create_signed_url.call_args_list]
        self.assertEqual(called_paths, ["owner-1/res-1.pdf", "resumes/owner-1/res-1.pdf"])

    async def test_get_latest_refreshes_signed_url_and_storage_failure_raises_502(self):
        db, bucket = self._mock_db(signed_url="https://signed.local/latest?token=fresh")
        latest_row = {
            "id": "res-latest",
            "user_id": "owner-1",
            "file_url": "https://legacy.invalid/public/resumes/owner-1/res-latest.pdf",
            "ats_score": 88.0,
            "ats_breakdown": {},
            "feedback": [],
            "created_at": "2026-01-01T00:00:00Z",
        }
        db.table.return_value.select.return_value.eq.return_value.order.return_value.limit.return_value.execute.return_value = SimpleNamespace(data=[latest_row])
        db.table.return_value.select.return_value.eq.return_value.execute.return_value = SimpleNamespace(data=[])

        res = await resume.get_latest_resume(user={"user_id": "owner-1"}, db=db)
        self.assertIsNotNone(res)
        self.assertEqual(res.file_url, "https://signed.local/latest?token=fresh")
        bucket.create_signed_url.assert_called_once_with("owner-1/res-latest.pdf", resume.SIGNED_URL_TTL_SECONDS)

        # Non-404 Storage signing error must raise explicit 502 (no public URL fallback)
        bucket.create_signed_url.side_effect = RuntimeError("storage internal error 500")
        with self.assertRaises(HTTPException) as ctx:
            await resume.get_latest_resume(user={"user_id": "owner-1"}, db=db)
        self.assertEqual(ctx.exception.status_code, 502)


class TestUploadValidation(unittest.IsolatedAsyncioTestCase):
    async def test_pdf_validation_blocks_malformed_truncated_empty_and_oversized_before_parser(self):
        user = {"user_id": "u1", "email": "a@b.com", "plan": "free"}
        db = MagicMock()

        with patch("routers.resume.parse_resume", new=AsyncMock()) as mock_resume_parser, \
             patch("routers.linkedin.analyze_linkedin_profile", new=AsyncMock()) as mock_li_parser, \
             patch("routers.job_match.parse_resume", new=MagicMock()) as mock_jm_parser:

            # Empty
            for fn in (
                lambda: resume.upload_resume(_make_upload("a.pdf", b""), None, user, db),
                lambda: linkedin.analyze_linkedin(_make_upload("a.pdf", b""), user, db),
                lambda: job_match.match_job_upload(_make_upload("a.pdf", b""), "jd", None, None, user, db),
            ):
                with self.assertRaises(HTTPException) as ctx:
                    await fn()
                self.assertEqual(ctx.exception.status_code, 400)

            # Malformed (wrong magic bytes)
            bad_magic = b"MZ\x90\x00not-a-pdf%%EOF"
            for fn in (
                lambda: resume.upload_resume(_make_upload("a.pdf", bad_magic), None, user, db),
                lambda: linkedin.analyze_linkedin(_make_upload("a.pdf", bad_magic), user, db),
                lambda: job_match.match_job_upload(_make_upload("a.pdf", bad_magic), "jd", None, None, user, db),
            ):
                with self.assertRaises(HTTPException) as ctx:
                    await fn()
                self.assertEqual(ctx.exception.status_code, 400)

            # Truncated (missing %%EOF)
            truncated = b"%PDF-1.5\n1 0 obj\n<< /Type /Catalog >>"
            with self.assertRaises(HTTPException) as trunc_ctx:
                await linkedin.analyze_linkedin(_make_upload("a.pdf", truncated), user, db)
            self.assertEqual(trunc_ctx.exception.status_code, 400)

            # Oversized (> 10MB)
            oversized = b"%PDF-1.4\n" + (b"0" * (MAX_PDF_SIZE_BYTES + 100)) + b"%%EOF"
            with self.assertRaises(HTTPException) as size_ctx:
                await resume.upload_resume(_make_upload("big.pdf", oversized), None, user, db)
            self.assertEqual(size_ctx.exception.status_code, 413)

            mock_resume_parser.assert_not_called()
            mock_li_parser.assert_not_called()
            mock_jm_parser.assert_not_called()

    async def test_audio_validation_rejects_mismatched_oversized_and_maps_valid_mime(self):
        user = {"user_id": "u1", "email": "a@b.com", "plan": "free"}

        with patch("routers.interview.transcribe_audio_with_groq", new=AsyncMock(return_value="hello world")) as mock_groq:
            # Empty
            with self.assertRaises(HTTPException) as ctx_empty:
                await interview.transcribe(_make_upload("voice.wav", b""), user)
            self.assertEqual(ctx_empty.exception.status_code, 400)

            # Unsupported extension
            with self.assertRaises(HTTPException) as ctx_ext:
                await interview.transcribe(_make_upload("script.exe", b"MZ\x90\x00"), user)
            self.assertEqual(ctx_ext.exception.status_code, 400)

            # Extension/content mismatch (.wav declared, MP3 ID3 bytes supplied)
            with self.assertRaises(HTTPException) as ctx_mismatch:
                await interview.transcribe(_make_upload("fake.wav", b"ID3\x03\x00\x00"), user)
            self.assertEqual(ctx_mismatch.exception.status_code, 400)

            # Oversized (> 25MB)
            oversized_wav = b"RIFF\x00\x00\x00\x00WAVE" + (b"\x00" * (MAX_AUDIO_SIZE_BYTES + 10))
            with self.assertRaises(HTTPException) as ctx_big:
                await interview.transcribe(_make_upload("huge.wav", oversized_wav), user)
            self.assertEqual(ctx_big.exception.status_code, 413)

            mock_groq.assert_not_called()

            # Valid .webm -> audio/webm
            res_webm = await interview.transcribe(_make_upload("clip.webm", b"\x1a\x45\xdf\xa3\x9f"), user)
            self.assertEqual(res_webm["text"], "hello world")
            self.assertEqual(mock_groq.call_args.kwargs["mime_type"], "audio/webm")

            # Valid .mp3 (ID3) -> audio/mpeg
            await interview.transcribe(_make_upload("clip.mp3", b"ID3\x04\x00"), user)
            self.assertEqual(mock_groq.call_args.kwargs["mime_type"], "audio/mpeg")

            # Valid .mp3 (raw MPEG frame sync without ID3) -> audio/mpeg
            await interview.transcribe(_make_upload("sync.mp3", b"\xff\xfb\x90\x00\x00"), user)
            self.assertEqual(mock_groq.call_args.kwargs["mime_type"], "audio/mpeg")

            # Valid .m4a, .mp4, .ogg, .flac
            for fname, sig, expected_mime in [
                ("voice.m4a", b"\x00\x00\x00\x20ftypM4A ", "audio/mp4"),
                ("voice.mp4", b"\x00\x00\x00\x18ftypmp42", "audio/mp4"),
                ("voice.ogg", b"OggS\x00\x02", "audio/ogg"),
                ("voice.flac", b"fLaC\x00\x00\x00\x22", "audio/flac"),
            ]:
                await interview.transcribe(_make_upload(fname, sig), user)
                self.assertEqual(mock_groq.call_args.kwargs["mime_type"], expected_mime)

            # Extension / signature mismatches
            for fname, bad_sig in [
                ("voice.ogg", b"fLaC\x00\x00"),
                ("voice.flac", b"OggS\x00\x02"),
                ("voice.m4a", b"RIFF\x00\x00\x00\x00WAVE"),
                ("voice.mp3", b"OggS\x00\x02"),
            ]:
                with self.assertRaises(HTTPException) as mismatch_ctx:
                    await interview.transcribe(_make_upload(fname, bad_sig), user)
                self.assertEqual(mismatch_ctx.exception.status_code, 400)

    async def test_jd_file_validation_allowlist_limits_and_downstream_isolation(self):
        user = {"user_id": "u1", "email": "a@b.com", "plan": "free"}
        db = MagicMock()
        db.table.return_value.insert.return_value.execute.return_value = SimpleNamespace(data=[{"id": "m1"}])

        dummy_match = SimpleNamespace(
            match_id="m1",
            resume_id="upload",
            match_score=85.0,
            semantic_similarity=80.0,
            technical_score=85.0,
            experience_score=80.0,
            soft_skills_score=75.0,
            keyword_heatmap={},
            bridge_advice="",
            skill_gap=SimpleNamespace(model_dump=lambda: {}),
            recommendations=[],
            model_copy=lambda update: SimpleNamespace(match_id=update["match_id"], resume_id=update["resume_id"], match_score=85.0),
        )

        # 3 MB valid resume passes 10 MB resume limit while >2 MB JD is rejected at 2 MB limit
        three_mb_pdf = b"%PDF-1.4\n" + (b"A" * (3 * 1024 * 1024)) + b"\n%%EOF"
        over_2mb_txt = b"B" * (MAX_JD_FILE_SIZE_BYTES + 10)

        with patch("routers.job_match.parse_resume", new=AsyncMock(return_value=([], "Valid resume text", {}))), \
             patch("routers.job_match.extract_pdf_text", return_value="PDF JD requirements") as mock_extract_pdf, \
             patch("routers.job_match.match_job_description", new=AsyncMock(return_value=dummy_match)) as mock_match:

            # 1. Rejected JD extensions (.html, .svg, .json, .sh, missing/path-like)
            for bad_name in ("jd.html", "jd.svg", "jd.json", "jd.sh", "folder/", ""):
                with self.assertRaises(HTTPException) as ctx:
                    await job_match.match_job_upload(
                        resume_file=_make_upload("cv.pdf", VALID_PDF),
                        jd_text=None,
                        target_role="Backend",
                        jd_file=_make_upload(bad_name, b"<html>hello</html>"),
                        user=user,
                        db=db,
                    )
                self.assertEqual(ctx.exception.status_code, 400)

            # 2. Invalid UTF-8 in .txt
            with self.assertRaises(HTTPException) as utf_ctx:
                await job_match.match_job_upload(
                    resume_file=_make_upload("cv.pdf", VALID_PDF),
                    jd_text=None,
                    target_role="Backend",
                    jd_file=_make_upload("jd.txt", b"\xff\xfe\xfd\x80"),
                    user=user,
                    db=db,
                )
            self.assertEqual(utf_ctx.exception.status_code, 400)

            # 3. Empty jd_file
            with self.assertRaises(HTTPException) as empty_ctx:
                await job_match.match_job_upload(
                    resume_file=_make_upload("cv.pdf", VALID_PDF),
                    jd_text=None,
                    target_role="Backend",
                    jd_file=_make_upload("jd.md", b""),
                    user=user,
                    db=db,
                )
            self.assertEqual(empty_ctx.exception.status_code, 400)

            # 4. Oversized > 2 MB jd_file (while 3 MB resume_file is accepted)
            with self.assertRaises(HTTPException) as big_jd_ctx:
                await job_match.match_job_upload(
                    resume_file=_make_upload("cv.pdf", three_mb_pdf),
                    jd_text=None,
                    target_role="Backend",
                    jd_file=_make_upload("jd.txt", over_2mb_txt),
                    user=user,
                    db=db,
                )
            self.assertEqual(big_jd_ctx.exception.status_code, 413)

            # Confirm none of the rejected JD uploads reached extract_pdf_text or match_job_description
            mock_extract_pdf.assert_not_called()
            mock_match.assert_not_called()

            # 5. Valid .pdf, .txt, and .md JDs succeed
            await job_match.match_job_upload(
                resume_file=_make_upload("cv.pdf", VALID_PDF),
                jd_text=None,
                target_role="Backend",
                jd_file=_make_upload("jd.pdf", VALID_PDF),
                user=user,
                db=db,
            )
            mock_extract_pdf.assert_called_once()

            await job_match.match_job_upload(
                resume_file=_make_upload("cv.pdf", VALID_PDF),
                jd_text=None,
                target_role="Backend",
                jd_file=_make_upload("jd.txt", b"Python FastAPI Engineer"),
                user=user,
                db=db,
            )
            await job_match.match_job_upload(
                resume_file=_make_upload("cv.pdf", VALID_PDF),
                jd_text=None,
                target_role="Backend",
                jd_file=_make_upload("jd.md", b"# Staff Engineer\n- Postgres"),
                user=user,
                db=db,
            )
            self.assertEqual(mock_match.await_count, 3)


if __name__ == "__main__":
    unittest.main()
