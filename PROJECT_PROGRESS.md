# Project progress

## Current phase
Phase 10 deployment baseline: Vercel public site and catalog API are live; Neon Free PostgreSQL is linked. Public account security, AI inference, voice, persistence, and privacy readiness remain unverified.

## Completed
- [x] Inspected environment; Python 3.12, Node/npm and Apple Silicon MacBook Air with 16 GB unified memory identified.
- [x] React/Vite responsive pages, routing, Tailwind and Lucide icons.
- [x] FastAPI versioned API and OpenAPI docs.
- [x] SQLAlchemy models and Alembic initial/document review migrations.
- [x] Argon2 password hashing, JWT, role checks and CLI admin provisioning.
- [x] Seeded subjects, labelled starter lessons, four subject quizzes (five questions each), student dashboard, lesson completion and saved quiz attempts.
- [x] Student dashboard shows each active topic's mastery percentage/completion status plus recent quiz titles and scores.
- [x] Teacher can create classrooms, share a join code, and view linked students' saved mastery and latest quiz score; students can join from their dashboard.
- [x] Admin can inspect classroom progress summaries and approve indexed educational documents.
- [x] Admin can list accounts, activate/deactivate student and teacher accounts, inspect account and service metrics, and review safe agent activity metadata.
- [x] Learning Centre: catalog seeding is idempotent, duplicate legacy rows are hidden, loading errors can be retried, and guests are directed to sign in before saving progress.
- [x] Lesson completion is returned for signed-in students and shown on lesson cards and reopened lessons; completion survives navigation and reload.
- [x] Expanded the Class 3 sample catalog to 15 lessons across all five subjects; Telugu drafts are labelled for fluent-speaker review.
- [x] Expanded each lesson with a fuller explanation, worked example, and short practice activity; backend startup refreshes existing starter lesson text.
- [x] Teacher PDF upload/list/index UI/API; admin approval queue. FAISS packages are optional and not installed.
- [x] Conditional LangGraph tutor flow, conversation persistence, safety check and agent event summaries.
- [x] BHASHINI translation/ASR/TTS adapters with credential gates; no credentials configured.
- [x] Voice-first tutor capture, authenticated audio upload, Whisper Tiny language detection and editable transcript.
- [x] Voice recognition uses beam search and pauses automatic sending for low-confidence language detection so the learner can review what was heard.
- [x] Tutor requests accept Whisper language codes so the LLM can reply in the detected language.
- [x] Added an optional backend-only Hugging Face hosted ASR route; no additional local model download is needed for API mode.
- [x] Added optional Deepgram Nova-3 multilingual ASR with returned language codes and Flux TTS voices for the provider's documented language catalog.
- [x] Architecture, API, syllabus mapping, evaluation plan and draft EN–TE data.
- [x] In-memory SQLite API tests using fake data.
- [x] Deployed the frontend and FastAPI service to Vercel; linked a Neon Free PostgreSQL resource.
- [x] Public health, subjects, lessons, and quizzes endpoints returned successful responses on 30 November 2026.

## Checks passed
- [x] Alembic upgrade on existing SQLite DB and clean scratch SQLite DB.
- [x] Backend: 18 tests passed with `.venv/bin/python -m pytest -q`, including normalized WAV payload shape, mocked Deepgram language detection/error details, and Hindi speech synthesis; frontend lint/build passed.
- [x] Authenticated speech endpoint returned an English transcript and detected language code from a WebM/Opus sample audio clip.
- [x] Qwen tutor text smoke checks ran for English, Telugu and Hindi; these are not fluent human evaluations.
- [x] Isolated CPU ASR smoke benchmark: about 1.9 seconds and 395 MB peak process memory for one sample; this was not measured while Ollama was loaded.
- [x] Final frontend npm run build passed.
- [x] Final frontend npm run lint passed without warnings.
- [x] Frontend routes visually reviewed earlier.
- [x] Backend suite: 9 passed; frontend production build and lint passed after lesson completion visibility changes.


## Known limitations
- Ollama and Qwen3 4B Instruct are installed and reachable locally; English tutor response was previously verified.
- Qwen tutor text smoke checks included English, Telugu and Hindi. These outputs have not had fluent human evaluation.
- No BHASHINI key/service IDs; cloud translation/TTS unavailable. Local Whisper ASR is installed in the backend environment.
- Hugging Face hosted ASR code has only been tested with a mocked response; it requires a valid inference token and account credits and has not been tested against live service.
- Deepgram speech code has only been tested with mocked responses; it requires a Deepgram API key and may incur usage charges. The existing voice workflow still generates the full Ollama answer before speaking and is not a streaming real-time agent.
- FAISS/embedding model not installed; RAG indexing not run.
- Class 3 has 15 starter lessons; Classes 1, 2, 4 and 5 do not yet have catalog lessons. The three Telugu drafts need fluent-speaker review.
- Teacher-student class linking and classroom progress summaries are implemented. Admin account controls cover student/teacher activation; role changes, account deletion, system-wide audit retention policies, and full teacher lesson editing remain unimplemented.
- Whisper Tiny detects many speech languages, not every language/dialect. English ASR was smoke-tested; Telugu and additional languages need human-reviewed end-to-end tests.
- The user's earlier sample audio is not available at its referenced Downloads path in this workspace, so the current ASR changes are covered by mocked tests but need a real child-speech sample and fluent Telugu transcription for accuracy evaluation.
- Draft Telugu references need human review; no BLEU/chrF scores are claimed.
- Q-learning, LoRA, tokenization and attention experiments remain planned.
- Public deployment only verifies basic site and catalog API responses. A stable `JWT_SECRET_KEY` must be configured in the Vercel backend environment before account flows are relied on; the current fallback is ephemeral across serverless cold starts.
- Public voice transcription, spoken AI responses, hosted model inference, and learner-data persistence have not been end-to-end verified. The public API cannot use Ollama on the developer’s Mac.
- No production security or child privacy review.
- Spoken replies depend on BHASHINI configuration or a matching device voice; available voices vary by language/device.

## Next recommended work
Set a stable `JWT_SECRET_KEY` in Vercel backend environment variables, then verify registration/login and persistence against Neon. Configure a reachable hosted inference and speech provider before claiming public voice tutoring. Review Telugu with a fluent speaker and run measured speech, latency, and privacy evaluations before expanding language claims.
