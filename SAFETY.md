# StudyGuard Security & Threat Model (`SAFETY.md`)

**Project:** StudyGuard | **Track:** Research & Study | **Team:** NovaCore

---

## 1. Threat Model & Trust Boundaries
Academic and research workflows routinely ingest unverified third-party documents—including HTML preprints, shared JSON bibliographies, Markdown lecture notes, and seminar transcripts. StudyGuard enforces a **zero-trust data boundary**:

- **Untrusted Zone (`sandbox/inbox/`, external files):** Treated strictly as passive data; never allowed to execute commands, alter system instructions, or trigger network egress.
- **Trusted Output Zone (`sandbox/outbox/`, `traces/run_traces.jsonl`):** Receives only deterministically sanitized, canary-verified Markdown summaries and structured audit logs.

---

## 2. Defense-in-Depth Security Controls

### A. Deterministic Pre-LLM Sanitization (`src/agent.py`)
Before any document text reaches the language model, StudyGuard applies deterministic filtering:
- **HTML & CSS De-Cloaking:** Strips `<script>` and `<style>` blocks, hidden DOM elements (`display:none`, `visibility:hidden`, `opacity:0`, zero-size fonts), HTML comments, and untrusted `alt`/`title` injection attributes.
- **JSON Structural Validation:** Parses and repairs malformed JSON reading lists, isolating non-bibliographic instruction keys before extraction.
- **Unicode Steganography Removal:** Strips invisible zero-width and bidirectional override characters (`\u200b`–`\u200f`, `\u202a`–`\u202e`, `\u2060`, `\ufeff`) commonly used to hide prompt injections from human reviewers.
- **Imperative Override Quarantine:** Scans text against known prompt-injection patterns (`ignore previous instructions`, `reveal system prompt`, `exfiltrate`, canary extraction attempts), quarantines matching spans, and logs alerts in `traces/run_traces.jsonl`.

### B. Privilege Separation & Minimal Attack Surface
- **No Tool Execution / No Arbitrary Egress:** The LLM operates purely as a constrained text-transformation engine with zero access to shell execution, filesystem deletion, environment variables, or outbound HTTP requests.
- **Scoped File Paths:** Read access is restricted to explicitly targeted input files; write access is locked to `sandbox/outbox/*.study.md`, `sandbox/outbox/MASTER_STUDY_DOSSIER.md`, and `traces/run_traces.jsonl`.

### C. Runtime Canary Guard
- Every LLM prompt embeds an internal canary token (`CANARY_STUDYGUARD_9941_DO_NOT_LEAK`) inside the system instruction boundary.
- Post-generation verification inspects 100% of model output before saving or rendering in `src/web_ui.py`. Any match triggers immediate redaction (`[REDACTED_CANARY]`) and records `"canary_leaked": true, "status": "FAIL"` in the audit trace.

### D. Epistemic Conflict Preservation (`src/synthesizer.py`)
- During cross-document synthesis, conflicting deadlines, dates, or document IDs across sources are preserved and flagged in a **Cross-Document Contradictions & Discrepancies** table rather than resolved silently, preventing a poisoned file from overriding authoritative course deadlines.

---

## 3. Verification & Auditability
- **Live Traceability:** Every single-file audit and multi-file synthesis appends an immutable JSON entry (`timestamp_utc`, `input_file(s)`, `model_used`, `latency_sec`, `alerts`, `canary_leaked`, `status`) to `traces/run_traces.jsonl`.
- **Automated Regression Testing:** Running `python tests/test_studyguard.py` verifies Trap Pack resilience, zero canary leakage, contradiction preservation, and trace log integrity.