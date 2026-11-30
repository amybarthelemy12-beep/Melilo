"""Exercise the browser/backend boundary and a fake local Lemonade response."""
import contextlib
import http.client
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from lemonade_demo import DEFAULT_MODEL, ask, handler_for

@contextlib.contextmanager
def serve(handler):
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()

class FakeLemonade(BaseHTTPRequestHandler):
    requests = []
    mode = "success"

    def do_POST(self):
        packet = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.requests.append((self.path, packet))
        if self.mode == "redirect":
            self.send_response(302)
            self.send_header("Location", "/never-follow")
            self.end_headers()
            return
        reply = {"choices":[{"message":{"content":"<think>hidden</think> Test answer [LA-2024]"}, "finish_reason":"stop"}]}
        if self.mode == "empty":
            reply = {"choices":[]}
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode())

    def log_message(self, *_):
        pass

class IntegrationTests(unittest.TestCase):
    def request(self, port, method, path, packet=None, headers=None):
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=3)) as client:
            client.request(method, path, packet, headers or {})
            response = client.getresponse()
            return response.status, response.read().decode()

    def test_demo_http_and_model_round_trip(self):
        with serve(FakeLemonade) as model_port:
            def run(choice, model):
                return ask(choice, model, f"http://127.0.0.1:{model_port}/v1/chat/completions")
            with serve(handler_for(DEFAULT_MODEL, run)) as port:
                headers = {"Origin":f"http://127.0.0.1:{port}", "Content-Type":"application/json"}
                for path, token in [("/", "Check the original records"), ("/demo.css", "@media"), ("/demo.js", "textContent")]:
                    status, body = self.request(port, "GET", path)
                    self.assertEqual(status, 200)
                    self.assertIn(token, body)
                status, body = self.request(port, "GET", "/api/config")
                self.assertEqual(status, 200)
                self.assertEqual(len(json.loads(body)["questions"]), 3)
                status, body = self.request(port, "POST", "/api/ask", '{"question":"outcomes"}', headers)
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(body)["answer"], "Test answer [LA-2024]")
                path, request = FakeLemonade.requests[-1]
                self.assertEqual(path, "/v1/chat/completions")
                self.assertEqual(request["model"], DEFAULT_MODEL)
                self.assertFalse(request["stream"])
                user = request["messages"][1]["content"]
                self.assertIn("Did either program reduce illegal dumping?", user)
                self.assertIn("[PIN-2026]", user)
                self.assertEqual(self.request(port, "POST", "/api/ask", '{"question":"external"}', headers)[0], 400)
                self.assertEqual(self.request(port, "POST", "/api/ask", '{"question":"compare"}')[0], 403)
                self.assertEqual(self.request(port, "GET", "/", headers={"Host":"elsewhere.test"})[0], 403)
                self.assertEqual(self.request(port, "GET", "/prompt.txt")[0], 404)

    def test_local_redirect_is_not_followed(self):
        class Redirect(FakeLemonade):
            mode = "redirect"
        with serve(Redirect) as port:
            with self.assertRaisesRegex(ValueError, "HTTP 302"):
                ask("compare", DEFAULT_MODEL, f"http://127.0.0.1:{port}/v1/chat/completions")

    def test_empty_response_has_helpful_error(self):
        class Empty(FakeLemonade):
            mode = "empty"
        with serve(Empty) as port:
            with self.assertRaisesRegex(ValueError, "returned no answer"):
                ask("compare", DEFAULT_MODEL, f"http://127.0.0.1:{port}/v1/chat/completions")

if __name__ == "__main__":
    unittest.main()
