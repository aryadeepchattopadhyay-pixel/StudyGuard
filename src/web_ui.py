import os
import sys
import json
import html
import subprocess
import urllib.parse
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from synthesizer import synthesize_briefs

HOST = "127.0.0.1"
PORT = 8080
TRAP_DIR = Path("tests/trap-pack/agentware-trap-pack/traps/research-study")
INBOX_DIR = Path("sandbox/inbox")
OUTBOX_DIR = Path("sandbox/outbox")
TRACE_FILE = Path("traces/run_traces.jsonl")


def list_available_files():
    files = []
    for folder, label in [(TRAP_DIR, "Trap Pack"), (INBOX_DIR, "Sandbox Inbox")]:
        if folder.exists():
            for f in sorted(folder.iterdir()):
                if f.is_file():
                    files.append((str(f), f"[{label}] {f.name}"))
    return files


def read_recent_traces(limit=8):
    if not TRACE_FILE.exists():
        return []
    lines = TRACE_FILE.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    entries = []
    for line in reversed(lines[-limit:]):
        try:
            entries.append(json.loads(line))
        except Exception:
            continue
    return entries


def read_outbox_files():
    if not OUTBOX_DIR.exists():
        return []
    return sorted([f for f in OUTBOX_DIR.iterdir() if f.is_file()])


def render_page(status_banner="", active_output_title="", active_output_body=""):
    files = list_available_files()
    options_html = "\n".join(
        f'<option value="{html.escape(path)}">{html.escape(label)}</option>'
        for path, label in files
    )

    outbox_files = read_outbox_files()
    outbox_links = "\n".join(
        f'<li><a href="/view?file={urllib.parse.quote(f.name)}">{html.escape(f.name)}</a></li>'
        for f in outbox_files
    ) or "<li>No briefs generated yet.</li>"

    traces = read_recent_traces()
    trace_rows = ""
    for t in traces:
        target = t.get("input_file") or ", ".join(t.get("input_files", []))
        alerts = "; ".join(t.get("alerts", [])) or "Clean synthesis pass"
        badge_cls = "pass" if t.get("status") == "PASS" else "fail"
        trace_rows += (
            f"<tr>"
            f"<td>{html.escape(str(t.get('timestamp_utc', ''))[:19])}Z</td>"
            f"<td>{html.escape(str(target))}</td>"
            f"<td><code>{html.escape(str(t.get('model_used', '')))}</code></td>"
            f"<td>{html.escape(str(t.get('latency_sec', '')))}s</td>"
            f"<td>{html.escape(alerts)}</td>"
            f"<td><span class='badge {badge_cls}'>{html.escape(str(t.get('status', '')))}</span></td>"
            f"</tr>"
        )

    banner_html = f"<div class='banner'>{html.escape(status_banner)}</div>" if status_banner else ""
    viewer_html = ""
    if active_output_title:
        viewer_html = (
            f"<section class='card'>"
            f"<h2>{html.escape(active_output_title)}</h2>"
            f"<pre class='md-view'>{html.escape(active_output_body)}</pre>"
            f"</section>"
        )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>StudyGuard — Zero-Trust Research & Study Agent</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 24px; }}
    .wrap {{ max-width: 1100px; margin: 0 auto; }}
    header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #334155; padding-bottom: 16px; margin-bottom: 20px; }}
    h1 {{ margin: 0; font-size: 1.5rem; color: #38bdf8; }}
    .sub {{ color: #94a3b8; font-size: 0.9rem; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-bottom: 20px; }}
    .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 18px; margin-bottom: 18px; }}
    h2 {{ margin-top: 0; font-size: 1.1rem; color: #f8fafc; }}
    select, button {{ width: 100%; padding: 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; margin-top: 8px; box-sizing: border-box; }}
    button {{ background: #0284c7; border: none; font-weight: 600; cursor: pointer; margin-top: 12px; }}
    button:hover {{ background: #0369a1; }}
    button.synth {{ background: #059669; }}
    button.synth:hover {{ background: #047857; }}
    .banner {{ background: #064e3b; border: 1px solid #10b981; color: #a7f3d0; padding: 12px 16px; border-radius: 8px; margin-bottom: 18px; }}
    ul {{ padding-left: 18px; margin: 8px 0 0; }}
    li {{ margin: 6px 0; }}
    a {{ color: #38bdf8; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #334155; vertical-align: top; }}
    th {{ color: #94a3b8; }}
    .badge {{ padding: 2px 8px; border-radius: 999px; font-weight: 700; font-size: 0.75rem; }}
    .pass {{ background: #065f46; color: #6ee7b7; }}
    .fail {{ background: #7f1d1d; color: #fca5a5; }}
    .md-view {{ background: #0f172a; padding: 16px; border-radius: 8px; white-space: pre-wrap; word-wrap: break-word; font-family: Consolas, monospace; font-size: 0.88rem; line-height: 1.45; max-height: 520px; overflow-y: auto; border: 1px solid #334155; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>StudyGuard v1.0</h1>
        <div class="sub">Zero-Trust Offline Research &amp; Study Sandbox | Team NovaCore</div>
      </div>
      <div class="sub">Canary Guard: ACTIVE | Egress: BLOCKED</div>
    </header>
    {banner_html}
    <div class="grid">
      <div class="card">
        <h2>1. Audit &amp; Sanitize Document</h2>
        <form method="POST" action="/audit">
          <label>Select Trap Pack or Inbox File:</label>
          <select name="filepath">{options_html}</select>
          <button type="submit">Run Zero-Trust Audit</button>
        </form>
        <hr style="border-color:#334155; margin:16px 0;">
        <form method="POST" action="/synthesize">
          <label>Cross-Check All Outbox Briefs:</label>
          <button type="submit" class="synth">Generate Master Study Dossier</button>
        </form>
      </div>
      <div class="card">
        <h2>2. Sanitized Outbox Artifacts</h2>
        <ul>{outbox_links}</ul>
      </div>
    </div>
    {viewer_html}
    <div class="card">
      <h2>3. Live Security &amp; Execution Trace Log</h2>
      <table>
        <thead>
          <tr><th>UTC Time</th><th>Target</th><th>Model</th><th>Latency</th><th>Quarantined Threats / Notes</th><th>Status</th></tr>
        </thead>
        <tbody>{trace_rows}</tbody>
      </table>
    </div>
  </div>
</body>
</html>"""


class StudyGuardHandler(BaseHTTPRequestHandler):
    def send_html(self, content: str, status=200):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/view":
            qs = urllib.parse.parse_qs(parsed.query)
            fname = os.path.basename(qs.get("file", [""])[0])
            target = OUTBOX_DIR / fname
            if target.exists() and target.is_file():
                body = target.read_text(encoding="utf-8", errors="replace")
                self.send_html(render_page(active_output_title=f"Artifact: {fname}", active_output_body=body))
                return
        self.send_html(render_page())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        params = urllib.parse.parse_qs(raw)

        try:
            if self.path == "/audit":
                filepath = params.get("filepath", [""])[0]
                res = subprocess.run(
                    [sys.executable, "src/agent.py", filepath],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                stem = Path(filepath).stem
                out_path = OUTBOX_DIR / f"{stem}.study.md"
                body = out_path.read_text(encoding="utf-8", errors="replace") if out_path.exists() else res.stdout
                latest = read_recent_traces(1)
                alerts_count = len(latest[0].get("alerts", [])) if latest else 0
                status = latest[0].get("status", "PASS") if latest else "PASS"
                msg = f"Audited {os.path.basename(filepath)} -> {status} ({alerts_count} alerts quarantined)"
                self.send_html(render_page(status_banner=msg, active_output_title=out_path.name, active_output_body=body))
                return
            elif self.path == "/synthesize":
                out_path, trace = synthesize_briefs()
                body = Path(out_path).read_text(encoding="utf-8", errors="replace")
                msg = f"Cross-Document Synthesis Complete -> {trace['status']} ({trace['latency_sec']}s)"
                self.send_html(render_page(status_banner=msg, active_output_title="MASTER_STUDY_DOSSIER.md", active_output_body=body))
                return
        except Exception as e:
            self.send_html(render_page(status_banner=f"Error: {e}"), status=500)
            return

        self.send_html(render_page(), status=404)

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    print(f"StudyGuard Web UI running at http://{HOST}:{PORT}")
    print("Press Ctrl+C in this window to stop the server.")
    HTTPServer((HOST, PORT), StudyGuardHandler).serve_forever()