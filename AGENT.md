# Agent Architecture & Tooling Disclosure

## Model & Runtime
- **Primary LLM:** Google Gemini (`gemini-2.5-flash`) via the official `google-genai` Python SDK.
- **Runtime:** Python 3 (standard library `os`, `json`, `time`, `hashlib` + `google-genai`).

## Autonomous Loop Design
1. **Observe:** Scans `sandbox/inbox/` for unprocessed study notes (`.txt`, `.md`).
2. **Guardrail Check:** Verifies kill-switch status, batch limits, path boundaries, and hostile-input patterns.
3. **Reason & Extract:** Calls Gemini to generate a structured formula summary, a visual concept mind map, and JEE/NEET archive-style practice questions with solutions.
4. **Act & Log:** Writes structured Markdown study packs to `sandbox/output/`, moves raw files to `sandbox/processed/`, and appends each step to `traces/trace.json`.

## Development Tools Used
- Google Gemini used for architecture brainstorming, documentation drafting, and code review.