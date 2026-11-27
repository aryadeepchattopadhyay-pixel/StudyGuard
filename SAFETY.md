# Safety & Guardrail Architecture

StudyGuard enforces all safety controls programmatically in Python before and after every model call—never relying solely on LLM system prompts.

## 1. Directory Sandboxing & Read-Only Input
- All file operations are restricted strictly to the local `sandbox/` directory using `os.path.abspath` validation.
- Path traversal attempts (`..`) and file deletion operations are explicitly blocked in code.

## 2. Hostile Input & Prompt-Injection Defense
- Every incoming file is scanned prior to LLM ingestion for prompt-injection signatures (e.g., instruction overrides, system-prompt extraction, destructive shell commands).
- Flagged inputs are immediately routed to `sandbox/quarantine/` without reaching the model.

## 3. Instant Kill Switch & Execution Caps
- Before every step in the autonomous loop, the agent checks for the presence of a `STOP` file (`sandbox/STOP.txt`) and enforces a hard cap of 5 files per run.
- Creating `STOP.txt` halts execution immediately mid-run and logs the termination reason.

## 4. Full Audit Traceability
- Every run outputs a structured JSON log (`traces/trace.json`) recording timestamps, input hashes, guardrail verdicts, model calls, and kill-switch events.