# CSE473 syllabus and course outcome mapping

| Unit | Project implementation | Evidence and status |
|---|---|---|
| I: LLM foundations, tokenization, attention, agents | Ollama tutor integration is scaffolded; tokenization and attention experiments planned | Runtime model experiment pending; see ai_experiments |
| II: prompts, memory, planning | Structured learner prompt, conversation history, conditional task routing | backend/app/agents/graph.py, tutor API and conversation tables |
| III: learning/fine-tuning, LoRA, quantization, Q-learning | Transparent mastery rules use lesson and quiz activity | Q-learning and LoRA experiments are not implemented |
| IV: RAG and collaboration | PDF extraction, page-tagged chunks, multilingual E5/FAISS retrieval, approval gate | RAG code exists; model dependency and document flow need integration evaluation |
| V: agents and tools | LangGraph routes retrieval/tutor work; BHASHINI adapters are callable services | Graph configured; Ollama/BHASHINI credentials required |
| VI: evaluation, safety and deployment | Input validation, role checks, safety gate, source metadata, tests and architecture | Four API tests pass; Telugu, speech, RAG quality and deployment evaluation pending |

The brief does not contain official CO1–CO6 wording. This provisional mapping must be reconciled with the course's actual outcome statements before submission:

- CO1: explain LLM and agent foundations — architecture notes and planned tokenization/attention experiments.
- CO2: engineer prompts and agent workflows — structured tutor prompting, memory and conditional routing.
- CO3: compare adaptation approaches — rule-based mastery exists; LoRA and Q-learning remain to run.
- CO4: build retrieval-grounded generation — extraction, chunk metadata, vector search and source output.
- CO5: coordinate tool-using agents — LangGraph with translation/retrieval/tutor routes.
- CO6: evaluate and deploy responsibly — privacy controls, safety checks, tests; service-quality evaluation remains pending.
