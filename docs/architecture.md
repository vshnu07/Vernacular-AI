# System architecture

## Runtime modes

- **Local development:** React/Vite on localhost:5173, FastAPI on 127.0.0.1:8000, SQLite by default (PostgreSQL via DATABASE_URL), optional Ollama on the same Mac, and local files for uploads and FAISS indexes.
- **Public deployment:** static React frontend, secured hosted FastAPI service, persistent PostgreSQL, private object storage for PDFs and indexes, and a separately reachable inference provider. The public service must never point at Ollama on a personal laptop.

## Request flow

The browser calls versioned /api/v1 routes through Vite's local proxy. FastAPI validates inputs with Pydantic, checks JWT role claims against the active database user, calls service modules, and stores durable application state with SQLAlchemy. Passwords use Argon2 hashes. Secrets belong in environment variables.

## AI and retrieval

The tutor graph uses conditional routing. Translation-only requests skip retrieval. Tutor questions call configured Ollama; textbook mode retrieves only indexed, approved documents matching learner grade. Retrieved chunks carry filename and page metadata. If there is no retrieval match, the answer must not claim textbook support. Graph output includes selected agent names and results; private reasoning is not returned or persisted.

RAG uses multilingual E5 small embeddings and FAISS, loaded lazily when indexing/search is requested. PDF text and page metadata are saved separately from the database. Scanned image-only PDFs need OCR, which is not included. Uploaded content remains unapproved until indexed and explicitly approved by an admin.

## Speech and translation

For local voice questions, the browser records a short audio clip with `MediaRecorder` and uploads it to the authenticated `/api/v1/speech/transcribe` endpoint. The backend decodes/resamples it to mono 16 kHz and lazily loads `faster-whisper` Tiny using CPU `int8`; Whisper detects the language and returns a transcript plus language probability. The learner can correct the transcript before sending it to the tutor. The detected language code is carried through the tutor request, answer, and saved messages. Audio uploads are limited to 10 MB and 90 seconds. If detection is wrong, the UI can submit the retained in-memory recording again with a learner-selected language hint; common Indian writing systems also provide a script-based language correction.

Whisper Tiny is multilingual but not universal; speech accuracy varies by language and accent and has only been smoke-checked with English audio so far. Qwen3 text responses were tried with English, Telugu and Hindi prompts, but no fluent human evaluation has been done. Do not claim a language/dialect until end-to-end speech, tutor response and (if advertised) TTS are evaluated. Text translation remains English–Telugu only. The speaker button uses configured BHASHINI for English/Telugu when available and otherwise tries a matching voice installed in the user's browser/device.

## Database

users owns role and authentication; student_profiles stores grade and preferred language. subjects contain topics, which contain lessons. conversations contain messages. translations, quizzes, quiz_attempts, and learning_progress record student learning. documents store upload metadata and review status. agent_logs store workflow summaries without chain-of-thought. Migration scripts define SQL schema; FAISS stays outside PostgreSQL with document IDs linking to metadata.

## Model and memory limits

Setup identified this Mac as Apple Silicon with 16 GB unified memory, despite the initial 8 GB estimate. The local Ollama installation already contains `qwen3:4b-instruct` (about 2.5 GB on disk), so the app uses that model to avoid another download. The graph uses a 2,048-token context and limits output to 160 tokens. Whisper Tiny is loaded only when a voice request arrives and runs in CPU `int8` mode. Measure memory and latency on this Mac before enabling additional local models at the same time. Compare the brief's Gemma 3 1B and Qwen2.5 1.5B candidates later only if needed, using a small reviewed multilingual set.

## Data safety

Student profile fields are limited to name, email, grade and preferred language. Do not put real child data in development fixtures. Public use requires institutional consent, privacy and child-safety review, rate limits, TLS, secret rotation, backups, and a retention policy. No public deployment has been performed.
