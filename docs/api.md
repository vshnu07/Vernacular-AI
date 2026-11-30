# API reference (local)

Base path: /api/v1. Interactive OpenAPI docs: http://127.0.0.1:8000/docs.

Protected routes use Authorization: Bearer <access_token>. Student accounts are created by registration. Teacher accounts can register for this course prototype; production should use invitation or admin provisioning. Admins are created only with python -m app.cli create-admin <email> after migration.

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | /health | public | Service liveness |
| POST | /auth/register | public | Register student or teacher |
| POST | /auth/login | public | Verify password and issue JWT |
| GET | /auth/me | signed in | Read current account |
| GET | /subjects, /lessons, /lessons/{id} | public | Read seeded catalogue |
| GET | /quizzes, /quizzes/{id} | public | Read quiz without answer key |
| POST | /quizzes/{id}/attempts | student | Grade attempt and update topic mastery |
| GET/PATCH | /students/me/dashboard, /students/me/profile | student | Read/update grade and learning state |
| POST | /students/me/lessons/{id}/complete | student | Save topic completion |
| POST/GET | /tutor/ask, /conversations | student | Ask configured model / list history |
| GET | /conversations/{id} | owner | Read own conversation |
| POST/GET | /translations, /translations/history | student/signed in | Translate through BHASHINI / own history |
| POST | /speech/transcribe | student | Upload microphone audio; return transcript, detected language code and model language probability |
| POST | /speech/synthesize | student | Generate BHASHINI TTS audio when that language is configured |
| POST/GET | /documents | teacher/admin | Upload and list private PDFs |
| POST | /documents/{id}/index | owner teacher/admin | Build FAISS index |
| POST | /documents/{id}/approve | admin | Approve indexed document for retrieval |
| GET | /teacher/overview, /admin/overview | role-protected | Role access overview |

Errors use JSON detail with standard codes: 401 missing/invalid token, 403 wrong role, 404 missing resource, 409 conflict/state issue, 413 file too large, 415 unsupported file, 422 invalid request, 503 unconfigured/unavailable AI provider.

`POST /speech/transcribe` expects multipart form data with a `file` audio field and optional `language_hint` ISO code. Without a hint, the local backend uses Whisper Tiny to detect language automatically; it accepts up to 10 MB and 90 seconds. Its response includes `transcript`, the detected ISO language `language` code, and `language_probability` (null for an explicitly selected hint) and `language_source` (`model`, `script`, or `selected`). The tutor then accepts that code in `POST /tutor/ask`, so its answer can follow the recognized language. Model coverage does not mean every language has been evaluated.

Never put API keys in the frontend. Do not submit children's sensitive content to external services without institutional review and appropriate consent.
