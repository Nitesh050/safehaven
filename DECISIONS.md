# Decisions (Day 0)

| Question | Answer | Notes |
|---|---|---|
| Model provider | Local only: Ollama (LLM) + Hugging Face (vision) | Meta Model API dropped. No API keys or per-call cost |
| Local LLM tool calling? (`qwen2.5:14b` via Ollama, `http://localhost:11434/v1`) | ☑ yes | `find_safe_route` called with correct args, 2.2 s |
| Maithili quality acceptable? | ☐ yes ☐ no | Auto-check 24 Dec: Maithili prompt answered in Hindi; 7b edge Hindi is fluent but vague. Native-speaker rating pending. Rated by: |
| Local vision (Grounding DINO tiny → SAM ViT-B) latency on MPS | 0.4–5 s per concept (warm) | Pipeline verified on a non-flood test image; first load downloads models (~5 min). Real flood photo still needed. | One concept per pass; box confidence from Grounding DINO, binary masks from SAM |
| Edge model | `qwen2.5:7b` on the laptop via Ollama | M4 Pro, 24 GB |
| WhatsApp test number | ☐ yes ☐ dropped | 2 h time-box |
| Deploy target (API) | ☐ Render ☐ Railway | |

## Submission fields (from Official Rules)

- 
