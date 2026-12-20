import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from models.interview import (
    AnswerFeedback,
    EvaluateSessionRequest,
    InterviewPlan,
    InterviewQuestion,
    NextQuestionRequest,
    ProctorReport,
    SaveProctorReportRequest,
    SessionAnswer,
    StartInterviewRequest,
    SubmitAnswerRequest,
)
from routers import interview
from services import interview_engine


def _sample_question(qid="q1"):
    return InterviewQuestion(
        question_id=qid,
        question="Explain REST vs GraphQL tradeoffs.",
        category="technical",
        difficulty="medium",
        expected_topics=["REST", "GraphQL", "caching"],
        follow_up_prompt="How does caching differ?",
    )


def _sample_feedback(qid="q1", score=8.0):
    return AnswerFeedback(
        question_id=qid,
        score=score,
        overall_score=score,
        clarity_score=8.0,
        technical_score=8.0,
        depth_score=7.5,
        communication_score=8.0,
        problem_solving_score=8.0,
        strengths=["Clear tradeoff discussion"],
        improvements=["Mention pagination"],
        model_answer_hint="Compare caching and over-fetching.",
        model_answer="REST fits cacheable resources while GraphQL fits flexible client queries.",
        coaching_tip="Use a concrete production example.",
    )


def _sample_llm_payload(score=8.5):
    return {
        "score": score,
        "overall_score": score,
        "clarity_score": 8.5,
        "technical_score": 8.5,
        "depth_score": 8.0,
        "communication_score": 8.5,
        "problem_solving_score": 8.5,
        "strengths": ["Strong structure", "Good tradeoffs"],
        "improvements": ["Add metrics"],
        "model_answer_hint": "Keep answers concise.",
        "model_answer": "A strong answer defines scope and tradeoffs.",
        "coaching_tip": "Lead with the architecture summary.",
    }


def _make_db(table_handlers=None):
    """Build a mocked Supabase client that records every table call."""
    calls = []
    table_handlers = table_handlers or {}

    class _TableStub:
        def __init__(self, name):
            self.name = name

        def select(self, *args, **kwargs):
            calls.append((self.name, "select", args))
            return self

        def insert(self, payload):
            calls.append((self.name, "insert", payload))
            handler = table_handlers.get((self.name, "insert"))
            if callable(handler):
                handler(payload)
            return self

        def update(self, payload):
            calls.append((self.name, "update", payload))
            handler = table_handlers.get((self.name, "update"))
            if callable(handler):
                handler(payload)
            return self

        def eq(self, *args, **kwargs):
            return self

        def order(self, *args, **kwargs):
            return self

        def limit(self, *args, **kwargs):
            return self

        def single(self):
            return self

        def execute(self):
            handler = table_handlers.get((self.name, "execute"))
            if callable(handler):
                return handler()
            return SimpleNamespace(data=[])

    db = MagicMock()
    db.table.side_effect = lambda name: _TableStub(name)
    return db, calls


class TestBC002InterviewStreaming(unittest.IsolatedAsyncioTestCase):
    def tearDown(self):
        interview.QUESTION_CACHE.clear()

    async def test_submit_answer_stream_returns_sse_streaming_response(self):
        interview.QUESTION_CACHE["sess-1"] = [_sample_question("q1").model_dump()]
        db, _ = _make_db(
            {
                ("interview_sessions", "execute"): lambda: SimpleNamespace(
                    data=[{"id": "sess-1", "user_id": "u1"}]
                )
            }
        )

        async def _fake_stream(**kwargs):
            yield "chunk-1"
            yield "chunk-2"

        payload = SubmitAnswerRequest(session_id="sess-1", question_id="q1", answer="My answer")
        with patch("routers.interview.stream_evaluate_answer", side_effect=_fake_stream):
            response = await interview.submit_answer_stream(
                payload=payload, user={"user_id": "u1"}, db=db
            )
            self.assertIsInstance(response, StreamingResponse)
            self.assertEqual(response.media_type, "text/event-stream")
            chunks = [c async for c in response.body_iterator]

        self.assertEqual(chunks, ["data: chunk-1\n\n", "data: chunk-2\n\n"])


class TestBC003ProctorReport501(unittest.IsolatedAsyncioTestCase):
    async def test_save_proctor_report_returns_501_without_db_dependency(self):
        import inspect
        sig = inspect.signature(interview.save_proctor_report)
        self.assertNotIn("db", sig.parameters)
        self.assertIn("user", sig.parameters)

        payload = SaveProctorReportRequest(
            session_id="sess-1",
            report=ProctorReport(
                trustScore=92.0,
                violations=[],
                elapsed=300,
                cameraStatus="active",
                faceStatus="detected",
                fullscreenActive=True,
                sessionRisk="low",
            ),
        )
        with self.assertRaises(HTTPException) as ctx:
            await interview.save_proctor_report(payload=payload, user={"user_id": "u1"})

        self.assertEqual(ctx.exception.status_code, 501)


class TestBC004InterviewDataContracts(unittest.IsolatedAsyncioTestCase):
    def tearDown(self):
        interview.QUESTION_CACHE.clear()

    async def test_start_interview_inserts_canonical_columns_only_and_caches_questions(self):
        db, calls = _make_db()
        plan = InterviewPlan(
            role="Backend Engineer",
            experience_level="junior",
            interview_type="mixed",
            difficulty="medium",
            num_questions=1,
            technical=1,
            behavioral=0,
            system_design=0,
        )
        q1 = _sample_question("q1")

        with patch("routers.interview.generate_questions", new=AsyncMock(return_value=(plan, [q1]))):
            resp = await interview.start_interview(
                payload=StartInterviewRequest(target_role="Backend Engineer", num_questions=1),
                user={"user_id": "u1"},
                db=db,
            )

        self.assertIn(resp.session_id, interview.QUESTION_CACHE)
        self.assertEqual(interview.QUESTION_CACHE[resp.session_id][0]["question_id"], "q1")
        inserts = [c for c in calls if c[0] == "interview_sessions" and c[1] == "insert"]
        self.assertEqual(len(inserts), 1)
        inserted_payload = inserts[0][2]
        for forbidden in ("questions", "answers", "feedback"):
            self.assertNotIn(forbidden, inserted_payload)

    async def test_start_interview_does_not_attempt_legacy_insert_on_failure(self):
        def _fail_insert(payload):
            raise RuntimeError("db error")

        db, calls = _make_db({("interview_sessions", "insert"): _fail_insert})
        plan = InterviewPlan(
            role="Backend Engineer",
            experience_level="junior",
            interview_type="mixed",
            difficulty="medium",
            num_questions=1,
            technical=1,
            behavioral=0,
            system_design=0,
        )

        with patch("routers.interview.generate_questions", new=AsyncMock(return_value=(plan, [_sample_question()]))):
            with self.assertRaises(HTTPException) as ctx:
                await interview.start_interview(
                    payload=StartInterviewRequest(target_role="Backend Engineer", num_questions=1),
                    user={"user_id": "u1"},
                    db=db,
                )

        self.assertEqual(ctx.exception.status_code, 500)
        inserts = [c for c in calls if c[0] == "interview_sessions" and c[1] == "insert"]
        self.assertEqual(len(inserts), 1)

    async def test_submit_answer_persists_normalized_answer_and_updates_overall_score(self):
        interview.QUESTION_CACHE["sess-1"] = [_sample_question("q1").model_dump()]
        exec_results = iter(
            [
                SimpleNamespace(data=[{"id": "sess-1", "user_id": "u1"}]),  # session lookup
                SimpleNamespace(data=[{"id": "ans-1"}]),  # insert interview_answers
                SimpleNamespace(data=[{"score": 6.0}, {"score": 8.0}]),  # select scores
                SimpleNamespace(data=[{"id": "sess-1"}]),  # update overall_score
            ]
        )
        db, calls = _make_db(
            {
                ("interview_sessions", "execute"): lambda: next(exec_results),
                ("interview_answers", "execute"): lambda: next(exec_results),
            }
        )

        with patch("routers.interview.evaluate_answer", new=AsyncMock(return_value=_sample_feedback("q1", 8.0))):
            fb = await interview.submit_answer(
                payload=SubmitAnswerRequest(session_id="sess-1", question_id="q1", answer="My answer"),
                user={"user_id": "u1"},
                db=db,
            )

        self.assertEqual(fb.score, 8.0)
        answer_inserts = [c for c in calls if c[0] == "interview_answers" and c[1] == "insert"]
        self.assertEqual(len(answer_inserts), 1)
        self.assertEqual(answer_inserts[0][2]["user_answer"], "My answer")

        session_updates = [c for c in calls if c[0] == "interview_sessions" and c[1] == "update"]
        self.assertEqual(len(session_updates), 1)
        self.assertEqual(session_updates[0][2], {"overall_score": 70.0})

    async def test_submit_answer_raises_500_without_legacy_fallback_or_score_update(self):
        interview.QUESTION_CACHE["sess-1"] = [_sample_question("q1").model_dump()]

        def _fail_insert(payload):
            raise RuntimeError("answers table down")

        db, calls = _make_db(
            {
                ("interview_sessions", "execute"): lambda: SimpleNamespace(
                    data=[{"id": "sess-1", "user_id": "u1", "answers": "[]", "feedback": "[]"}]
                ),
                ("interview_answers", "insert"): _fail_insert,
            }
        )

        with patch("routers.interview.evaluate_answer", new=AsyncMock(return_value=_sample_feedback("q1", 7.5))), \
             self.assertLogs("hirenix.interview", level="ERROR") as logs:
            with self.assertRaises(HTTPException) as ctx:
                await interview.submit_answer(
                    payload=SubmitAnswerRequest(session_id="sess-1", question_id="q1", answer="My answer"),
                    user={"user_id": "u1"},
                    db=db,
                )

        self.assertEqual(ctx.exception.status_code, 500)
        self.assertEqual(ctx.exception.detail, "Could not save interview answer.")
        self.assertTrue(any("interview answer persistence failed" in m for m in logs.output))
        session_updates = [c for c in calls if c[0] == "interview_sessions" and c[1] == "update"]
        self.assertEqual(session_updates, [])

    async def test_evaluate_session_updates_overall_score_without_feedback_column(self):
        interview.QUESTION_CACHE["sess-1"] = [_sample_question("q1").model_dump()]
        db, calls = _make_db(
            {
                ("interview_sessions", "execute"): lambda: SimpleNamespace(
                    data=[{"id": "sess-1", "user_id": "u1"}]
                )
            }
        )

        with patch("routers.interview.evaluate_answer", new=AsyncMock(return_value=_sample_feedback("q1", 8.0))):
            summary = await interview.evaluate_session(
                payload=EvaluateSessionRequest(
                    session_id="sess-1",
                    answers=[SessionAnswer(question_id="q1", answer="My answer")],
                ),
                user={"user_id": "u1"},
                db=db,
            )

        self.assertEqual(summary.overall_score, 80.0)
        session_updates = [c for c in calls if c[0] == "interview_sessions" and c[1] == "update"]
        self.assertEqual(len(session_updates), 1)
        self.assertEqual(session_updates[0][2], {"overall_score": 80.0})
        self.assertNotIn("feedback", session_updates[0][2])

    async def test_question_cache_empty_simulates_restart_and_ignores_legacy_column(self):
        # Even if legacy DB row contains a "questions" field, _get_session_questions uses QUESTION_CACHE only.
        self.assertEqual(
            interview._get_session_questions({"questions": json.dumps([_sample_question().model_dump()])}, "missing"),
            [],
        )

    async def test_next_question_updates_cache_without_writing_questions_column(self):
        interview.QUESTION_CACHE["sess-1"] = [_sample_question("q1").model_dump()]
        db, calls = _make_db(
            {
                ("interview_sessions", "execute"): lambda: SimpleNamespace(
                    data=[{"id": "sess-1", "user_id": "u1", "target_role": "Backend Engineer"}]
                ),
                ("interview_answers", "execute"): lambda: SimpleNamespace(data=[]),
            }
        )
        new_q = _sample_question("q2")

        with patch("routers.interview.generate_next_question", new=AsyncMock(return_value=new_q)):
            result = await interview.next_question(
                payload=NextQuestionRequest(
                    session_id="sess-1",
                    current_question_id="q1",
                    answer="My answer",
                    difficulty="medium",
                    experience_level="mid",
                    interview_type="mixed",
                    num_questions=3,
                ),
                user={"user_id": "u1"},
                db=db,
            )

        self.assertEqual(result.question_id, "q2")
        self.assertEqual([q["question_id"] for q in interview.QUESTION_CACHE["sess-1"]], ["q1", "q2"])
        session_updates = [c for c in calls if c[0] == "interview_sessions" and c[1] == "update"]
        self.assertEqual(session_updates, [])


class TestBC005ProviderSelection(unittest.IsolatedAsyncioTestCase):
    async def test_groq_only_uses_groq_and_skips_nvidia(self):
        mock_groq = AsyncMock(
            return_value={"choices": [{"message": {"content": json.dumps(_sample_llm_payload(9.0))}}]}
        )
        mock_nvidia = AsyncMock()

        with patch.object(interview_engine.settings, "groq_api_key", "groq-key"), \
             patch.object(interview_engine.settings, "nvidia_api_key", None), \
             patch("services.interview_engine.invoke_groq_llm", new=mock_groq), \
             patch("services.interview_engine.invoke_nvidia_llm", new=mock_nvidia):
            fb = await interview_engine.evaluate_answer("q1", "Q?", "Answer", "technical", ["caching"])

        mock_groq.assert_awaited_once()
        mock_nvidia.assert_not_awaited()
        self.assertEqual(fb.score, 9.0)

    async def test_nvidia_only_uses_nvidia_and_skips_groq(self):
        mock_groq = AsyncMock()
        mock_nvidia = AsyncMock(
            return_value={"choices": [{"message": {"content": json.dumps(_sample_llm_payload(8.2))}}]}
        )

        with patch.object(interview_engine.settings, "groq_api_key", None), \
             patch.object(interview_engine.settings, "nvidia_api_key", "nvidia-key"), \
             patch("services.interview_engine.invoke_groq_llm", new=mock_groq), \
             patch("services.interview_engine.invoke_nvidia_llm", new=mock_nvidia):
            fb = await interview_engine.evaluate_answer("q1", "Q?", "Answer", "technical", ["caching"])

        mock_groq.assert_not_awaited()
        mock_nvidia.assert_awaited_once()
        self.assertEqual(fb.score, 8.2)

    async def test_both_configured_tries_groq_first_then_nvidia_fallback(self):
        mock_groq = AsyncMock(side_effect=RuntimeError("groq unavailable"))
        mock_nvidia = AsyncMock(
            return_value={"choices": [{"message": {"content": json.dumps(_sample_llm_payload(7.8))}}]}
        )

        with patch.object(interview_engine.settings, "groq_api_key", "groq-key"), \
             patch.object(interview_engine.settings, "nvidia_api_key", "nvidia-key"), \
             patch("services.interview_engine.invoke_groq_llm", new=mock_groq), \
             patch("services.interview_engine.invoke_nvidia_llm", new=mock_nvidia):
            fb = await interview_engine.evaluate_answer("q1", "Q?", "Answer", "technical", ["caching"])

        mock_groq.assert_awaited_once()
        mock_nvidia.assert_awaited_once()
        self.assertEqual(fb.score, 7.8)

    async def test_neither_configured_uses_heuristic_fallback(self):
        mock_groq = AsyncMock()
        mock_nvidia = AsyncMock()

        with patch.object(interview_engine.settings, "groq_api_key", None), \
             patch.object(interview_engine.settings, "nvidia_api_key", None), \
             patch("services.interview_engine.invoke_groq_llm", new=mock_groq), \
             patch("services.interview_engine.invoke_nvidia_llm", new=mock_nvidia):
            fb = await interview_engine.evaluate_answer(
                "q1",
                "Explain caching tradeoffs.",
                "Caching reduces database load with TTL and invalidation tradeoffs in production.",
                "technical",
                ["caching", "tradeoffs"],
            )

        mock_groq.assert_not_awaited()
        mock_nvidia.assert_not_awaited()
        self.assertEqual(fb.question_id, "q1")
        self.assertGreaterEqual(fb.score, 0.0)
        self.assertLessEqual(fb.score, 10.0)


if __name__ == "__main__":
    unittest.main()
