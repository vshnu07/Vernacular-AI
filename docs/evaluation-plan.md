# Evaluation plan

No quality score is claimed until the associated experiment runs on reviewed data.

## English–Telugu translation

educational_data/evaluation/translation_en_te.jsonl is a small project-authored seed set, not an external benchmark. Have Telugu references independently reviewed and record reviewer/date before calculating metrics. Report BLEU and chrF with tokenizer/library and corpus version, plus human ratings for meaning, child-friendly wording, and spelling. Do not use draft seeds as evidence of translation quality.

## RAG

Prepare held-out questions with expected document/page IDs. Measure Recall@K, MRR, passage relevance, citation correctness and answer groundedness. Include unanswerable questions and confirm that the tutor says when no approved source was found. Version documents and question sets.

## LLM and agent flow

Record correctness, relevance, age appropriateness, Telugu quality (human review), safety, routing accuracy, tool success, latency and peak memory. Compare Gemma 3 1B and Qwen2.5 1.5B only after separate benchmarks on the same short set/context. Store aggregate results, not child transcripts.

## Speech

Use consenting speakers and reviewed transcripts. The local prototype now uses Whisper Tiny via `faster-whisper` to detect a language and transcribe microphone recordings. Report WER by language, environment, speaker and audio condition, and language-detection accuracy separately. The current smoke test covers English only; collect and review Telugu and other target-language speech before claiming support. Evaluate response-language matching and Telugu TTS with fluent/native speakers for wording, pronunciation and naturalness. Browser/system TTS and BHASHINI TTS are separate providers.

## Safety and privacy

Test age-inappropriate requests, harmful instructions, personal-data requests, prompt injection in PDFs, unauthorized document access and cross-user conversation access. Review retention and consent before use with children. These checks do not replace institutional review.
