import unittest
import asyncio
import io
import wave
import httpx
import numpy as np
from unittest.mock import patch
from collections.abc import Generator
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.main import app
from app.core.security import create_access_token, hash_password
from app.models.entities import AgentLog, Lesson, Quiz, User
from app.services.catalog import LESSON_DATA, QUIZ_DATA, seed_catalog
from app.speech.service import _audio_as_wav_bytes, _provider_http_error, _transcribe_audio, _transcribe_deepgram, _transcribe_huggingface, synthesize


class ApiFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.TestingSession = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
        Base.metadata.create_all(self.engine)
        with self.TestingSession() as db:
            seed_catalog(db)

        def override_db() -> Generator[Session, None, None]:
            with self.TestingSession() as session:
                yield session

        app.dependency_overrides[get_db] = override_db
        # No context manager means the production startup seed never touches the user DB.
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def register(self, role: str = "student") -> str:
        response = self.client.post("/api/v1/auth/register", json={"name": "Test Learner", "email": f"learner-{role}@example.test", "password": "a-safe-test-password", "role": role, "grade": 3, "preferred_language": "en"})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["access_token"]

    def test_health_and_seeded_subjects(self) -> None:
        self.assertEqual(self.client.get("/api/v1/health").json()["status"], "ok")
        subjects = self.client.get("/api/v1/subjects").json()
        self.assertEqual(len(subjects), 5)
        self.assertTrue(any(subject["name_te"] == "తెలుగు" for subject in subjects))

    def test_authentication_and_role_protection(self) -> None:
        token = self.register()
        headers = {"Authorization": f"Bearer {token}"}
        self.assertEqual(self.client.get("/api/v1/auth/me", headers=headers).json()["role"], "student")
        self.assertEqual(self.client.get("/api/v1/admin/overview", headers=headers).status_code, 403)
        login = self.client.post("/api/v1/auth/login", json={"email": "learner-student@example.test", "password": "a-safe-test-password"})
        self.assertEqual(login.status_code, 200)
        wrong = self.client.post("/api/v1/auth/login", json={"email": "learner-student@example.test", "password": "wrong-password"})
        self.assertEqual(wrong.status_code, 401)

    def test_teacher_can_create_class_and_see_joined_student_progress(self) -> None:
        teacher_headers = {"Authorization": f"Bearer {self.register('teacher')}"}
        student_headers = {"Authorization": f"Bearer {self.register('student')}"}
        created = self.client.post("/api/v1/teacher/classrooms", headers=teacher_headers, json={"name": "Sunshine Class", "grade": 3})
        self.assertEqual(created.status_code, 201, created.text)
        code = created.json()["invite_code"]
        joined = self.client.post("/api/v1/students/me/classroom", headers=student_headers, json={"invite_code": code.lower()})
        self.assertEqual(joined.status_code, 200, joined.text)
        self.assertEqual(joined.json(), {"name": "Sunshine Class", "grade": 3})

        lesson = self.client.get("/api/v1/lessons", headers=student_headers).json()[0]
        completed = self.client.post(f"/api/v1/students/me/lessons/{lesson['id']}/complete", headers=student_headers)
        self.assertEqual(completed.status_code, 200)
        classrooms = self.client.get("/api/v1/teacher/classrooms", headers=teacher_headers).json()
        student = classrooms[0]["students"][0]
        self.assertEqual(student["name"], "Test Learner")
        self.assertEqual(student["completed_topics"], 1)
        self.assertEqual(student["average_mastery"], 80)
        self.assertEqual(self.client.get("/api/v1/admin/classrooms", headers=teacher_headers).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/teacher/overview", headers=teacher_headers).json()["linked_students"], 1)
        self.assertEqual(self.client.get("/api/v1/students/me/dashboard", headers=student_headers).json()["classroom"]["name"], "Sunshine Class")

    def test_admin_can_manage_non_admin_account_and_view_safe_activity(self) -> None:
        student_token = self.register("student")
        with self.TestingSession() as db:
            student = db.scalar(select(User).where(User.email == "learner-student@example.test"))
            admin = User(name="Site Admin", email="admin@example.test", password_hash=hash_password("another-safe-password"), role="admin")
            db.add(admin)
            db.add(AgentLog(user_id=student.id, agent_name="tutor", action="educational_request", outcome="completed", duration_ms=25, summary="Private internal note"))
            db.commit()
            admin_id = admin.id
            student_id = student.id
        admin_headers = {"Authorization": f"Bearer {create_access_token(admin_id, 'admin')}"}
        self.assertEqual(self.client.get("/api/v1/admin/users", headers=admin_headers).status_code, 200)
        metrics = self.client.get("/api/v1/admin/metrics", headers=admin_headers).json()
        self.assertEqual(metrics["students"], 1)
        self.assertEqual(metrics["teachers"], 0)
        activity = self.client.get("/api/v1/admin/activity", headers=admin_headers).json()
        self.assertEqual(activity[0]["agent_name"], "tutor")
        self.assertNotIn("Private internal note", str(activity))
        disabled = self.client.patch(f"/api/v1/admin/users/{student_id}/status", headers=admin_headers, json={"is_active": False})
        self.assertEqual(disabled.status_code, 200, disabled.text)
        self.assertFalse(disabled.json()["is_active"])
        self.assertEqual(self.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {student_token}"}).status_code, 401)
        self.assertEqual(self.client.patch(f"/api/v1/admin/users/{admin_id}/status", headers=admin_headers, json={"is_active": False}).status_code, 422)

    def test_quiz_attempt_saves_score_and_progress(self) -> None:
        headers = {"Authorization": f"Bearer {self.register()}"}
        quiz = self.client.get("/api/v1/quizzes").json()[0]
        result = self.client.post(f"/api/v1/quizzes/{quiz['id']}/attempts", headers=headers, json={"answers": [1, 0, 2, 1, 1]})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["score"], 100)
        self.assertEqual(result.json()["correct_answers"], [True, True, True, True, True])
        dashboard = self.client.get("/api/v1/students/me/dashboard", headers=headers).json()
        self.assertEqual(dashboard["completed_topics"], 1)
        self.assertEqual(dashboard["topic_progress"][0]["mastery_percentage"], 100)
        self.assertEqual(dashboard["recent_quizzes"][0]["title"], quiz["title"])

    def test_subject_quizzes_are_listed_and_seed_refreshes_content(self) -> None:
        quizzes = self.client.get("/api/v1/quizzes").json()
        self.assertEqual(len(quizzes), len(QUIZ_DATA))
        self.assertTrue(all(len(quiz["questions"]) == 5 for quiz in quizzes))
        self.assertEqual(quizzes[0]["title"], "Fractions and number sense")
        with self.TestingSession() as db:
            quiz = db.scalar(select(Quiz).where(Quiz.title == "Fractions and number sense"))
            quiz.questions = []
            db.commit()
            seed_catalog(db)
            db.refresh(quiz)
            self.assertEqual(len(quiz.questions), 5)

    def test_student_can_read_and_complete_seeded_lesson(self) -> None:
        headers = {"Authorization": f"Bearer {self.register()}"}
        lessons_response = self.client.get("/api/v1/lessons", headers=headers)
        lesson = lessons_response.json()[0]
        self.assertTrue(lesson["content"])
        self.assertFalse(lesson["is_completed"])
        response = self.client.post(f"/api/v1/students/me/lessons/{lesson['id']}/complete", headers=headers)
        self.assertEqual(response.status_code, 200, response.text)
        refreshed_lesson = next(item for item in self.client.get("/api/v1/lessons", headers=headers).json() if item["id"] == lesson["id"])
        self.assertTrue(refreshed_lesson["is_completed"])
        self.assertTrue(self.client.get(f"/api/v1/lessons/{lesson['id']}", headers=headers).json()["is_completed"])
        dashboard = self.client.get("/api/v1/students/me/dashboard", headers=headers).json()
        saved_topic = next(item for item in dashboard["topic_progress"] if item["topic_id"] == lesson["topic_id"])
        self.assertEqual(saved_topic["mastery_percentage"], 80)
        self.assertTrue(saved_topic["is_completed"])

    def test_catalog_seed_is_idempotent_and_lesson_list_hides_old_duplicates(self) -> None:
        with self.TestingSession() as db:
            initial_count = db.scalar(select(func.count()).select_from(Lesson))
            seed_catalog(db)
            self.assertEqual(db.scalar(select(func.count()).select_from(Lesson)), initial_count)
            lesson = db.scalar(select(Lesson).order_by(Lesson.id))
            db.add(Lesson(topic_id=lesson.topic_id, title=lesson.title, content=lesson.content, language=lesson.language, source_label=lesson.source_label))
            db.commit()

        lessons = self.client.get("/api/v1/lessons?grade=3").json()
        self.assertEqual(len(lessons), 15)
        self.assertEqual(len({(item["subject"], item["title"]) for item in lessons}), len(lessons))
        telugu_lessons = [item for item in lessons if item["language"] == "te"]
        self.assertEqual(len(telugu_lessons), 3)
        self.assertTrue(all("needs fluent-speaker review" in item["source_label"] for item in telugu_lessons))

    def test_catalog_seed_refreshes_existing_lesson_content(self) -> None:
        lesson_title = "Fractions are equal parts"
        expected_content = next(item[4] for item in LESSON_DATA if item[3] == lesson_title)
        with self.TestingSession() as db:
            lesson = db.scalar(select(Lesson).where(Lesson.title == lesson_title))
            lesson.content = "Old short lesson text."
            db.commit()
            seed_catalog(db)
            db.refresh(lesson)
            self.assertEqual(lesson.content, expected_content)

    def test_tutor_status_reports_installed_configured_model(self) -> None:
        headers = {"Authorization": f"Bearer {self.register()}"}

        class FakeResponse:
            def raise_for_status(self) -> None:
                return None

            def json(self) -> dict:
                return {"models": [{"name": "qwen3:4b-instruct"}]}

        class FakeClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return None

            async def get(self, url: str):
                self_url = url
                if not self_url.endswith("/api/tags"):
                    raise AssertionError(f"Unexpected Ollama URL: {self_url}")
                return FakeResponse()

        with patch("app.api.routes.tutor.httpx.AsyncClient", return_value=FakeClient()):
            response = self.client.get("/api/v1/tutor/status", headers=headers)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["ready"])
        self.assertEqual(response.json()["model"], "qwen3:4b-instruct")

    def test_translation_endpoint_returns_and_saves_translated_text(self) -> None:
        headers = {"Authorization": f"Bearer {self.register()}"}

        async def fake_translate(text: str, source_language: str, target_language: str) -> tuple[str, str]:
            self.assertEqual((text, source_language, target_language), ("Good morning", "en", "te"))
            return "శుభోదయం", "Ollama · test-model"

        with patch("app.api.routes.translations.translate_text", side_effect=fake_translate):
            response = self.client.post("/api/v1/translations", headers=headers, json={"text": "Good morning", "source_language": "en", "target_language": "te"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["translated_text"], "శుభోదయం")
        self.assertEqual(response.json()["provider"], "Ollama · test-model")
        history = self.client.get("/api/v1/translations/history", headers=headers)
        self.assertEqual(history.json()[0]["translated_text"], "శుభోదయం")

    def test_speech_recognition_uses_beam_search_and_preserves_telugu_script(self) -> None:
        calls = {}

        class FakeWhisper:
            def transcribe(self, audio, **options):
                calls.update(options)
                return [SimpleNamespace(text="నేను బాగున్నాను")], SimpleNamespace(language="te", language_probability=0.92)

        with patch("app.speech.service._decode_audio", return_value=object()), patch("app.speech.service._load_whisper_model", return_value=FakeWhisper()):
            transcript, language, probability, source = _transcribe_audio(b"fake audio")
        self.assertEqual(transcript, "నేను బాగున్నాను")
        self.assertEqual(language, "te")
        self.assertIsNone(probability)
        self.assertEqual(source, "script")
        self.assertEqual(calls["beam_size"], 5)

    def test_hosted_speech_api_keeps_telugu_script_and_uses_backend_token(self) -> None:
        calls = {}

        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return {"text": "నేను బాగున్నాను"}

        class FakeClient:
            def __init__(self, timeout):
                calls["timeout"] = timeout

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                return None

            async def post(self, url, headers, content):
                calls.update(url=url, headers=headers, content=content)
                return FakeResponse()

        with patch("app.speech.service.settings.huggingface_token", "test-secret"), patch("app.speech.service.httpx.AsyncClient", FakeClient):
            result = asyncio.run(_transcribe_huggingface(b"audio bytes"))
        self.assertEqual(result, ("నేను బాగున్నాను", "te", None, "script"))
        self.assertEqual(calls["headers"]["Authorization"], "Bearer test-secret")
        self.assertEqual(calls["content"], b"audio bytes")

    def test_deepgram_detects_hindi_and_sends_audio_type(self) -> None:
        calls = {}

        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return {"results": {"channels": [{"alternatives": [{"transcript": "नमस्ते, मैं ठीक हूँ।", "languages": ["hi"]}]}]}}

        class FakeClient:
            def __init__(self, timeout):
                calls["timeout"] = timeout

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                return None

            async def post(self, url, params, headers, content):
                calls.update(url=url, params=params, headers=headers, content=content)
                return FakeResponse()

        with patch("app.speech.service.settings.deepgram_api_key", "test-secret"), patch("app.speech.service._audio_as_wav_bytes", return_value=b"RIFF wav bytes"), patch("app.speech.service.httpx.AsyncClient", FakeClient):
            result = asyncio.run(_transcribe_deepgram(b"audio bytes", None, "audio/webm;codecs=opus"))
        self.assertEqual(result, ("नमस्ते, मैं ठीक हूँ।", "hi", None, "api"))
        self.assertEqual(calls["headers"]["Content-Type"], "audio/wav")
        self.assertEqual(calls["content"], b"RIFF wav bytes")
        self.assertEqual(calls["params"][1], ("language", "multi"))

    def test_deepgram_error_reports_status_without_credentials(self) -> None:
        request = httpx.Request("POST", "https://api.deepgram.com/v1/listen")
        response = httpx.Response(401, request=request, json={"err_code": "INVALID_AUTH", "err_msg": "Invalid credentials"})
        error = httpx.HTTPStatusError("request failed", request=request, response=response)
        message = str(_provider_http_error("Deepgram transcription", error))
        self.assertIn("HTTP 401", message)
        self.assertIn("INVALID_AUTH", message)
        self.assertNotIn("test-secret", message)

    def test_deepgram_audio_normalization_produces_mono_16khz_pcm_wav(self) -> None:
        with patch("app.speech.service._decode_audio", return_value=np.array([0.0, 0.5, -0.5], dtype=np.float32)):
            wav_bytes = _audio_as_wav_bytes(b"browser recording")
        with wave.open(io.BytesIO(wav_bytes), "rb") as audio:
            self.assertEqual(audio.getnchannels(), 1)
            self.assertEqual(audio.getframerate(), 16000)
            self.assertEqual(audio.getsampwidth(), 2)
            self.assertEqual(audio.getnframes(), 3)

    def test_deepgram_synthesis_uses_matching_hindi_voice(self) -> None:
        calls = {}

        class FakeResponse:
            content = b"fake mp3 audio"

            def raise_for_status(self):
                pass

        class FakeClient:
            def __init__(self, timeout):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                return None

            async def post(self, url, params, headers, json):
                calls.update(url=url, params=params, headers=headers, json=json)
                return FakeResponse()

        with patch("app.speech.service.settings.tts_provider", "deepgram"), patch("app.speech.service.settings.deepgram_api_key", "test-secret"), patch("app.speech.service.httpx.AsyncClient", FakeClient):
            encoded, mime_type = asyncio.run(synthesize("नमस्ते", "hi"))
        self.assertEqual(encoded, "ZmFrZSBtcDMgYXVkaW8=")
        self.assertEqual(mime_type, "audio/mpeg")
        self.assertEqual(calls["params"]["model"], "flux-anjali-hi")

    def test_tutor_request_saves_model_reply_and_history(self) -> None:
        headers = {"Authorization": f"Bearer {self.register()}"}
        fake_state = {
            "answer": "A fraction shows equal parts of a whole.",
            "sources": [],
            "agents": ["coordinator", "tutor", "evaluation_safety", "adaptive_learning"],
            "recommendation": "Try a short practice quiz after this explanation.",
        }
        with patch("app.api.routes.tutor.learning_graph.invoke", return_value=fake_state):
            response = self.client.post("/api/v1/tutor/ask", headers=headers, json={"message": "What is a fraction?", "language": "en"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["reply"], fake_state["answer"])
        conversation_id = response.json()["conversation_id"]
        history = self.client.get(f"/api/v1/conversations/{conversation_id}", headers=headers)
        self.assertEqual([message["role"] for message in history.json()["messages"]], ["user", "assistant"])


if __name__ == "__main__":
    unittest.main()
