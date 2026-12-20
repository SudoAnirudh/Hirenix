import asyncio
import importlib
import io
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import APIRouter, HTTPException, UploadFile

from models.analysis import JobMatchResponse, SkillGapResult
from routers import job_match, roadmap
from services import nvidia_client
from services.telemetry_service import TelemetryService


def _load_main_module():
    """Import an isolated main.py module without polluting shared sys.modules state.

    - If 'main' is already cached in sys.modules, it is returned untouched so any
      real routers.agent mount on a shared main.app is preserved.
    - If 'main' is not yet loaded, 'routers.agent' is temporarily stubbed only
      during import to bypass the pre-existing Python 3.12.13 pydantic.v1/langsmith
      import bug, and BOTH sys.modules['routers.agent'] and sys.modules['main']
      are restored/removed in finally so no fake router remains cached on a shared
      sys.modules['main'].app.
    """
    if "main" in sys.modules:
        return sys.modules["main"]

    fake_agent = SimpleNamespace(router=APIRouter())
    had_agent = "routers.agent" in sys.modules
    prev_agent = sys.modules.get("routers.agent")
    sys.modules["routers.agent"] = fake_agent
    try:
        return importlib.import_module("main")
    finally:
        sys.modules.pop("main", None)
        if had_agent:
            sys.modules["routers.agent"] = prev_agent
        else:
            sys.modules.pop("routers.agent", None)


main = _load_main_module()

VALID_PDF = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"


def _make_upload(filename: str, data: bytes, content_type: str = "application/octet-stream") -> UploadFile:
    return UploadFile(
        file=io.BytesIO(data),
        filename=filename,
        headers={"content-type": content_type},
    )


class _FakeStreamResponse:
    def __init__(self, lines, *, raise_exc=None):
        self._lines = lines
        self._raise_exc = raise_exc

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    def raise_for_status(self):
        if self._raise_exc is not None:
            raise self._raise_exc

    async def aiter_lines(self):
        for line in self._lines:
            yield line


class _FakeAsyncClient:
    def __init__(self, response):
        self._response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    def stream(self, *args, **kwargs):
        return self._response


class TestBC001JobMatchUploadAsyncContract(unittest.IsolatedAsyncioTestCase):
    async def test_match_job_upload_awaits_three_tuple_parse_resume(self):
        resume_upload = _make_upload("resume.pdf", VALID_PDF, "application/pdf")
        jd_upload = _make_upload("jd.txt", b"Looking for Python and FastAPI", "text/plain")
        user = {"user_id": "user-123"}
        db = MagicMock()
        db.table.return_value.insert.return_value.execute.return_value = SimpleNamespace(data=[{"id": "m1"}])

        expected = JobMatchResponse(
            match_id="temp",
            resume_id="upload",
            match_score=88.0,
            technical_score=90.0,
            experience_score=85.0,
            soft_skills_score=80.0,
            semantic_similarity=85.0,
            fit_verdict="Strong Fit",
            pros=["Strong Python background"],
            cons=[],
            skill_gap=SkillGapResult(
                mandatory_missing=[],
                competitive_missing=[],
                matched_skills=["Python", "FastAPI"],
            ),
            keyword_heatmap={"Python": "matched", "FastAPI": "matched"},
            recommendations=["Highlight FastAPI"],
            bridge_advice=[],
        )

        mock_parse = AsyncMock(return_value=([], "Experienced Python and FastAPI engineer", SimpleNamespace()))
        mock_match = AsyncMock(return_value=expected)

        with patch("routers.job_match.parse_resume", new=mock_parse), \
             patch("routers.job_match.match_job_description", new=mock_match):
            res = await job_match.match_job_upload(
                resume_file=resume_upload,
                jd_text=None,
                target_role="Backend Engineer",
                jd_file=jd_upload,
                user=user,
                db=db,
            )

        mock_parse.assert_awaited_once_with(VALID_PDF)
        mock_match.assert_awaited_once_with(
            "Experienced Python and FastAPI engineer",
            "Looking for Python and FastAPI",
            "Backend Engineer",
        )
        self.assertEqual(res.match_score, 88.0)
        self.assertEqual(res.resume_id, "upload")
        db.table.assert_called_with("job_matches")

    async def test_invalid_resume_still_blocked_before_parse_resume(self):
        resume_upload = _make_upload("bad.pdf", b"not a pdf", "application/pdf")
        mock_parse = AsyncMock()

        with patch("routers.job_match.parse_resume", new=mock_parse):
            with self.assertRaises(HTTPException) as ctx:
                await job_match.match_job_upload(
                    resume_file=resume_upload,
                    jd_text="Python role",
                    target_role="Engineer",
                    jd_file=None,
                    user={"user_id": "user-123"},
                    db=MagicMock(),
                )

        self.assertEqual(ctx.exception.status_code, 400)
        mock_parse.assert_not_awaited()


class TestBC012RoadmapHttpExceptionHandling(unittest.IsolatedAsyncioTestCase):
    async def test_generate_roadmap_preserves_400_when_no_resume(self):
        db = MagicMock()
        empty_res = SimpleNamespace(data=[])
        db.table.return_value.select.return_value.eq.return_value.order.return_value.limit.return_value.execute.return_value = empty_res

        with self.assertRaises(HTTPException) as ctx:
            await roadmap.generate_roadmap(
                target_role="Backend Engineer",
                username="guest",
                user={"user_id": "user-123"},
                db=db,
            )

        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("No resume found", ctx.exception.detail)

    async def test_generate_roadmap_masks_unexpected_error_without_traceback_print(self):
        db = MagicMock()
        db.table.return_value.select.return_value.eq.return_value.order.return_value.limit.return_value.execute.side_effect = RuntimeError(
            "secret-db-detail"
        )

        with patch("traceback.print_exc") as mock_print_exc:
            with self.assertRaises(HTTPException) as ctx:
                await roadmap.generate_roadmap(
                    target_role="Backend Engineer",
                    username="guest",
                    user={"user_id": "user-123"},
                    db=db,
                )

        self.assertEqual(ctx.exception.status_code, 500)
        self.assertEqual(ctx.exception.detail, "Roadmap generation failed.")
        mock_print_exc.assert_not_called()


class TestBC013TelemetryAndNvidiaStreaming(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.telemetry = TelemetryService()
        self.telemetry._initialize()

    def test_nvidia_stream_keys_are_pre_initialized(self):
        for suffix in (
            "total_calls",
            "success_calls",
            "fallback_calls",
            "total_latency_ms",
            "estimated_tokens",
        ):
            self.assertEqual(self.telemetry.metrics[f"nvidia_stream_{suffix}"], 0)

        self.telemetry.track_call("nvidia_stream", success=True, latency_ms=12.5, tokens=10)
        summary = self.telemetry.get_summary("nvidia_stream")
        self.assertEqual(summary["total_calls"], 1)
        self.assertEqual(summary["success_rate"], 100.0)
        self.assertEqual(summary["total_estimated_tokens"], 10)

    def test_unknown_provider_logs_warning_and_initializes_safely(self):
        with self.assertLogs("hirenix.telemetry", level="WARNING") as logs:
            self.telemetry.track_call("custom_provider", success=False, latency_ms=5.0)
        self.assertTrue(any("custom_provider" in msg for msg in logs.output))
        summary = self.telemetry.get_summary("custom_provider")
        self.assertEqual(summary["total_calls"], 1)
        self.assertEqual(summary["fallback_rate"], 100.0)

    async def test_stream_nvidia_llm_yields_chunks_and_tracks_success(self):
        sse_lines = [
            'data: {"choices":[{"delta":{"content":"Hello "}}]}',
            'data: {"choices":[{"delta":{"content":"world"}}]}',
            "data: [DONE]",
        ]
        fake_client = _FakeAsyncClient(_FakeStreamResponse(sse_lines))

        with patch.object(nvidia_client.settings, "nvidia_api_key", "test-key"), \
             patch("services.nvidia_client.httpx.AsyncClient", return_value=fake_client):
            chunks = [c async for c in nvidia_client.stream_nvidia_llm([{"role": "user", "content": "hi"}])]

        self.assertEqual("".join(chunks), "Hello world")
        self.assertEqual(self.telemetry.metrics["nvidia_stream_success_calls"], 1)
        self.assertEqual(self.telemetry.metrics["nvidia_stream_fallback_calls"], 0)

    async def test_stream_nvidia_llm_masks_raw_exception_and_tracks_fallback(self):
        fake_client = _FakeAsyncClient(_FakeStreamResponse([], raise_exc=RuntimeError("sensitive internal token leak")))

        with patch.object(nvidia_client.settings, "nvidia_api_key", "test-key"), \
             patch("services.nvidia_client.httpx.AsyncClient", return_value=fake_client):
            chunks = [c async for c in nvidia_client.stream_nvidia_llm([{"role": "user", "content": "hi"}])]

        self.assertEqual(chunks, ["Error during streaming response."])
        self.assertNotIn("sensitive internal token leak", chunks[0])
        self.assertEqual(self.telemetry.metrics["nvidia_stream_fallback_calls"], 1)


class TestBC014KeepaliveLifecycle(unittest.IsolatedAsyncioTestCase):
    async def asyncTearDown(self):
        task = getattr(main.app.state, "keepalive_task", None)
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        main.app.state.keepalive_task = None

    async def test_load_main_module_restores_routers_agent_and_does_not_cache_stub_main(self):
        sentinel = object()
        had_agent = "routers.agent" in sys.modules
        prev_agent = sys.modules.get("routers.agent")
        had_main = "main" in sys.modules
        prev_main = sys.modules.get("main")
        sys.modules["routers.agent"] = sentinel
        sys.modules.pop("main", None)
        try:
            loaded = _load_main_module()
            self.assertIsNotNone(loaded)
            self.assertIs(sys.modules.get("routers.agent"), sentinel)
            # The stubbed main module (carrying fake_agent.router) must NOT remain cached globally
            self.assertNotIn("main", sys.modules)
            agent_paths = {
                r.path for r in loaded.app.routes if getattr(r, "path", "").startswith("/agent")
            }
            if hasattr(sys.modules.get("routers"), "agent"):
                # When real routers.agent was already bound on the routers package (e.g. by Batch 3),
                # Python's `from routers import agent` resolves the real router on main.app.
                self.assertEqual(
                    agent_paths,
                    {"/agent/chat", "/agent/approve", "/agent/history", "/agent/approvals"},
                )
            else:
                self.assertEqual(agent_paths, set())

            # A pre-existing shared 'main' module is returned untouched
            fake_existing_main = SimpleNamespace(app=SimpleNamespace(routes=["real-route"]))
            sys.modules["main"] = fake_existing_main
            self.assertIs(_load_main_module(), fake_existing_main)
            self.assertEqual(fake_existing_main.app.routes, ["real-route"])
            self.assertIs(sys.modules.get("routers.agent"), sentinel)
        finally:
            if had_agent:
                sys.modules["routers.agent"] = prev_agent
            else:
                sys.modules.pop("routers.agent", None)
            if had_main:
                sys.modules["main"] = prev_main
            else:
                sys.modules.pop("main", None)

    async def test_startup_creates_single_task_and_shutdown_cancels_cleanly(self):
        main.app.state.keepalive_task = None

        await main.start_scheduler()
        first_task = main.app.state.keepalive_task
        self.assertIsNotNone(first_task)
        self.assertFalse(first_task.done())

        # Duplicate startup call must not spawn a second loop
        await main.start_scheduler()
        second_task = main.app.state.keepalive_task
        self.assertIs(first_task, second_task)

        with patch("dependencies.close_auth_http_client", new=AsyncMock()) as mock_close:
            await main.shutdown_auth_client()

        self.assertTrue(first_task.cancelled() or first_task.done())
        self.assertIsNone(main.app.state.keepalive_task)
        mock_close.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
