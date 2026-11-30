"""Loopback-only Melilo demo for the Lemonade OpenAI API."""
import argparse
import json
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

HERE = Path(__file__).resolve().parent
LEMONADE = "http://127.0.0.1:13305/v1/chat/completions"
DEFAULT_MODEL = "Qwen3-4B-GGUF"
QUESTIONS = {
    "compare": "What happened when other communities offered free tire disposal?",
    "outcomes": "Did either program reduce illegal dumping? What evidence is missing?",
    "design": "What practical design choices did these counties use, and what would we need to track locally?",
}
ASSETS = {
    "/": ("lemonade_demo.html", "text/html; charset=utf-8"),
    "/demo.css": ("lemonade_demo.css", "text/css; charset=utf-8"),
    "/demo.js": ("lemonade_demo.js", "text/javascript; charset=utf-8"),
}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def ask(question_id, model, endpoint=LEMONADE):
    _, _, source_packet = (HERE / "prompt.txt").read_text(encoding="utf-8").partition("\n")
    if "[LA-2024]" not in source_packet or "[PIN-2026]" not in source_packet:
        raise ValueError("The evidence packet is missing or incomplete.")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": (
                "Compare the supplied government records in plain English. Use only the evidence packet. "
                "Cite its source IDs next to claims. Never imply that collection volume proves less dumping. "
                "Separate observations from suggestions and label unknown results. Keep the answer under 250 words."
            )},
            {"role": "user", "content": "Question: " + QUESTIONS[question_id] + "\n" + source_packet},
        ],
        "temperature": 0.1, "max_tokens": 1500, "stream": False,
    }
    request = Request(endpoint, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    start = time.monotonic()
    opener = build_opener(ProxyHandler({}), NoRedirect())
    try:
        with opener.open(request, timeout=180) as response:
            output = json.loads(response.read(1024 * 1024))
    except HTTPError as exc:
        raise ValueError(f"Lemonade returned HTTP {exc.code}. Confirm the selected model is downloaded and available.") from exc
    except (URLError, TimeoutError) as exc:
        raise ValueError("Could not reach local Lemonade. Open Lemonade, check port 13305, and try again.") from exc
    try:
        choice = output["choices"][0]
        answer = choice["message"]["content"]
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ValueError("Lemonade returned no answer. Try again or choose another installed chat model.") from exc
    answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()
    if not answer or answer.startswith("<think>"):
        raise ValueError("The model returned reasoning without a final answer. Try an instruct model.")
    return {"answer": answer, "model": model, "durationSeconds": round(time.monotonic() - start, 1), "truncated": choice.get("finish_reason") == "length"}

def handler_for(model, run=ask):
    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, kind, body):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(body)

        def json(self, status, value):
            self.respond(status, "application/json; charset=utf-8", json.dumps(value).encode())

        def origin(self):
            return f"http://127.0.0.1:{self.server.server_port}"

        def eligible_host(self):
            return self.headers.get("Host") == self.origin().removeprefix("http://")

        def do_GET(self):
            if not self.eligible_host():
                return self.json(403, {"error": "Use the exact 127.0.0.1 URL printed in the terminal."})
            if self.path == "/api/config":
                return self.json(200, {"model": model, "questions": QUESTIONS})
            if self.path not in ASSETS:
                return self.json(404, {"error": "Not found."})
            name, kind = ASSETS[self.path]
            return self.respond(200, kind, (HERE / name).read_bytes())

        def do_POST(self):
            if not self.eligible_host() or self.headers.get("Origin") != self.origin():
                return self.json(403, {"error": "This demo accepts only requests from its local page."})
            if self.path != "/api/ask":
                return self.json(404, {"error": "Not found."})
            if self.headers.get_content_type() != "application/json":
                return self.json(415, {"error": "Expected a JSON request."})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 1 <= size <= 1024:
                    raise ValueError
                data = json.loads(self.rfile.read(size))
                key = data.get("question") if isinstance(data, dict) else None
                if not isinstance(key, str) or key not in QUESTIONS:
                    raise ValueError
            except (ValueError, UnicodeError):
                return self.json(400, {"error": "Choose a question from the demo."})
            try:
                return self.json(200, run(key, model))
            except (ValueError, OSError) as exc:
                return self.json(502, {"error": str(exc) if isinstance(exc, ValueError) else "Could not read the local demo files."})

        def log_message(self, format, *args):
            pass
    return Handler

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", default=DEFAULT_MODEL, help="Lemonade chat model ID")
    cli.add_argument("--port", type=int, default=8765)
    args = cli.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.:/+-]{1,160}", args.model):
        cli.error("Use a valid local Lemonade model ID.")
    if not 1024 <= args.port <= 65535:
        cli.error("Port must be between 1024 and 65535.")
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(args.model)) as server:
        print(f"Open http://127.0.0.1:{args.port}/   |   Ctrl+C to stop", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
