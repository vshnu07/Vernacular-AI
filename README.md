# Vernacular AI

**Learn in your mother tongue.**

Repository: https://github.com/vshnu07/Vernacular-AI

A CSE473 prototype for primary learning in English and Telugu. It includes a React/Vite interface and FastAPI service with student/teacher authentication, role-protected routes, starter lessons/quizzes, saved progress, document upload, and optional LangGraph/RAG modules.

**Verified:** local UI lint/build, API authentication and role checks, seeded lessons/quizzes, saved quiz and lesson progress, teacher-created classrooms with student join codes and progress rosters, admin account activation controls and safe agent activity metadata, SQLite migrations, eighteen backend tests, and an authenticated local speech transcription request. Hosted Deepgram routes are mocked in tests only and have not been live-verified. Tutor needs Ollama/the configured model; translation and speech quality need human evaluation. This is not ready for public use with children.

## Run locally

Needs Node/npm and Python 3.12. SQLite is the default development database. The setup computer is an Apple Silicon MacBook Air with 16 GB unified memory.

Backend terminal, from project root:

    cd backend
    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    alembic upgrade head
    python -m app

API: http://127.0.0.1:8000 and interactive docs at http://127.0.0.1:8000/docs. Run the migration before the first launch. The app seeds five subjects, 15 Class 3 starter lessons and four five-question practice quizzes for Mathematics, Science, English and Social Studies. Lessons now include fuller explanations, examples, and short practice activities. Telugu drafts are app-authored and need fluent-speaker review; none of the lessons are presented as textbook content.

Frontend terminal, from project root:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Vite forwards /api requests to FastAPI.

Register student or teacher accounts in the UI. Teachers can create classrooms and share the generated join code; students enter that code on their dashboard to join and share their saved learning progress with that teacher. Admins can activate or deactivate student/teacher accounts, inspect classroom progress, review and approve indexed documents, and inspect safe agent event metadata. Admin accounts cannot be edited through the dashboard. To create an admin after migration:

    cd backend
    source .venv/bin/activate
    python -m app.cli create-admin admin@example.test

The CLI prompts for the password without echoing it.

## Checks

    cd backend
    source .venv/bin/activate
    python -m unittest discover -s tests -v
    python -m pip check

    cd frontend
    npm run build
    npm run lint

## AI configuration

- **Tutor:** Ollama 0.40.18 is installed on the development Mac. A local Qwen3 4B Instruct model is already present (about 2.5 GB on disk), so the backend selects `qwen3:4b-instruct` by default. Voice transcripts pass their detected ISO language code to the tutor. Response quality still needs fluent human review.
- **Voice conversation:** browser-recorded audio goes through FastAPI and is normalized to mono 16 kHz WAV before Deepgram transcription. Speech recognition can use local faster-whisper, Hugging Face Whisper, or optional Deepgram Nova-3 multilingual. Deepgram returns language metadata; its optional Flux TTS route selects a matching voice for configured languages. Choose `SPEECH_PROVIDER=deepgram`, `TTS_PROVIDER=deepgram`, and configure `DEEPGRAM_API_KEY` in the backend environment to use that route. Audio is sent to Deepgram and usage may be charged after credits. Provider code has mocked tests only; it has not been live-verified. The full Ollama answer is generated before speech playback starts, so the current workflow is turn-based, not real-time streaming. Do not claim support quality for a language without human-reviewed evaluation.
- **Translation:** the app uses configured BHASHINI English–Telugu service IDs when present; otherwise it asks the configured Ollama model for a local English–Telugu translation. Keep Ollama running for local fallback. Model translations can be inaccurate and need fluent-speaker review. Other language pairs are not implemented in the translation page.
- **RAG:** install backend/requirements-ai.txt only when ready to test indexing. That downloads ML dependencies and multilingual-e5-small on first use. Upload a text PDF, build the index, then have an admin approve it. OCR is not implemented.
- Whisper Tiny recognizes many speech languages, not every language or dialect. Qwen3 responses were smoke-checked using English, Telugu and Hindi text prompts, but none had fluent human evaluation. Do not advertise an untested language as supported.

## Privacy and deployment

### Render demo deployment

The repository includes `render.yaml` for a free Render Blueprint with a FastAPI service and a Vite static site. Connect this GitHub repository to Render and create a Blueprint from the repository root. The frontend uses `VITE_API_BASE_URL` to call the Render API; when that variable is empty, local development and the existing Vercel rewrites continue to use `/api` on the same origin.

This setup is for a temporary demonstration only. It uses SQLite on Render's ephemeral filesystem, so accounts, progress, and other database records can disappear after restarts or deploys. The free web service can sleep when idle, and the local Ollama model on the development Mac is not available to Render. Voice transcription defaults to local Whisper and may exceed the free service's 512 MB memory. Do not enter real children's data or present the hosted AI/voice features as verified. Render's free Postgres expires 30 days after creation, so this Blueprint does not create one.

**Public site:** https://vernacular-ai-three.vercel.app (Vercel). The public landing page and read-only `/api/v1/health`, `/api/v1/subjects`, `/api/v1/lessons`, and `/api/v1/quizzes` endpoints were checked on 30 November 2026. A Neon Free PostgreSQL resource is linked to the Vercel project. This verifies basic hosting and catalog APIs, not production readiness.

Before enabling real accounts, configure a stable `JWT_SECRET_KEY` in Vercel backend environment variables; the code currently generates an ephemeral default when it is absent, which can invalidate tokens across serverless cold starts. Public voice tutoring, hosted model inference, TTS, durable learner data, and language quality have not been end-to-end verified. The public API cannot depend on Ollama on a personal Mac.

Local database, uploads, chunks and FAISS indexes are development data and ignored by Git. Use fake learner data. Public use needs consent and institutional child-safety/privacy review, secured backend, private file/vector storage, monitoring, backups and a retention policy. Free hosting may cap uptime, CPU, storage, bandwidth and request time. Do not use real children’s data until privacy, account security, persistence, and recovery have been reviewed.

## Structure

- frontend/ React pages, components and API client.
- backend/app/ API, SQLAlchemy entities, services, LangGraph, RAG and provider adapters.
- backend/migrations/ versioned schema.
- backend/tests/ in-memory API flow tests.
- ai_experiments/ course experiment areas (planned).
- educational_data/evaluation/ draft English–Telugu examples requiring review.
- docs/ architecture, API, syllabus mapping and evaluation plan.

See PROJECT_PROGRESS.md for verified status and limitations.
