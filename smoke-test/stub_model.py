"""Stub OpenAI-compatible model server for the harness smoke test.

Returns scripted, role-based replies so serve.py's planner -> worker ->
verifier loop can run end to end with no real model, no key, no network.
The API key here is a dummy local value, not a real credential.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PLAN = (
    "Plan:\n"
    "1. Deliverable: /app/files/output/memo.md — short calculation memo.\n"
    "2. Read /app/input.txt for span and load, compute max bending moment "
    "M = w L^2 / 8 with python3, write the memo with the formula and result.\n"
    "3. Verify: re-open the memo and check the number and units (kN·m)."
)
SUMMARY = (
    "Deliverable: /app/files/output/memo.md — calculation memo. "
    "Maximum bending moment 54.0 kN·m (M = w L^2 / 8 = 12 x 6^2 / 8). "
    "Method: simply supported beam, uniform load; recomputed with python3."
)
MEMO = (
    "# Bending moment memo\n\n"
    "Simply supported beam, span L = 6 m, uniform load w = 12 kN/m.\n\n"
    "Maximum bending moment M = w L^2 / 8 = 12 x 36 / 8 = 54.0 kN·m.\n\n"
    "Assumptions: static uniform load, no self-weight, elastic behaviour.\n"
)


def _tool_call(name, args):
    return {
        "id": "call_1",
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(args)},
    }


def _reply(content=None, tool_calls=None):
    msg = {"role": "assistant", "content": content}
    if tool_calls:
        msg["tool_calls"] = tool_calls
    return {
        "id": "chatcmpl-smoke",
        "object": "chat.completion",
        "created": 0,
        "model": "gemini-3.8-flash",
        "choices": [{
            "index": 0,
            "message": msg,
            "finish_reason": "tool_calls" if tool_calls else "stop",
        }],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150,
        },
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n) or b"{}")
        msgs = body.get("messages", [])
        system = ""
        if msgs and isinstance(msgs[0].get("content"), str):
            system = msgs[0]["content"]
        tool_msgs = [m for m in msgs if m.get("role") == "tool"]
        tool_text = " ".join(m.get("content", "") for m in tool_msgs)

        if "plan an engineering task" in system:  # planner
            resp = _reply(PLAN) if tool_msgs else _reply(
                None, [_tool_call("read_file", {"path": "/app/input.txt"})]
            )
        elif "check an engineer's work" in system:  # verifier
            resp = _reply("PASS") if tool_msgs else _reply(
                None,
                [_tool_call("read_file", {"path": "/app/files/output/memo.md"})],
            )
        else:  # worker
            if "wrote" in tool_text:
                resp = _reply(SUMMARY)
            elif "exit code" in tool_text:
                resp = _reply(
                    None,
                    [_tool_call(
                        "write_file",
                        {"path": "/app/files/output/memo.md", "content": MEMO},
                    )],
                )
            else:
                resp = _reply(
                    None,
                    [_tool_call(
                        "bash",
                        {"command": "python3 -c \"print(12*6**2/8)\""},
                    )],
                )
        data = json.dumps(resp).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
