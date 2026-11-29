"""Mock evaluator: speaks the PLE serve protocol (v1) to the harness.

Connects to serve.py's WebSocket, sends a small calculation task, executes
exec/read_file/write_file requests against a local workdir, records log/usage
frames, and captures the harness's `done` final message.
"""
import asyncio
import base64
import json
import subprocess
import sys

import websockets

WORKDIR = "/tmp/smoke-task"
OUT = "/tmp/smoke-task-result.json"

TASK = {
    "type": "task",
    "protocol": 1,
    "session": "smoke-001",
    "instruction": (
        "Compute the maximum bending moment for a simply supported beam. "
        "Input data is in /app/input.txt (span and uniform load). "
        "Write the deliverable to /app/files/output/memo.md as a short "
        "calculation memo stating the maximum bending moment in kN·m and the "
        "formula used. Then reply with a short summary."
    ),
    "workdir": "/app",
    "limits": {
        "agent_timeout_sec": 3600,
        "exec_timeout_sec": 600,
        "max_output_bytes": 100000,
        "max_write_bytes": 10000000,
    },
    "mcp_servers": [],
}


def _run(cmd):
    p = subprocess.run(
        ["bash", "-c", cmd], cwd=WORKDIR, capture_output=True,
        text=True, timeout=120,
    )
    return p.returncode, p.stdout + p.stderr


async def main():
    transcript = []
    async with websockets.connect(
        "ws://127.0.0.1:8767", max_size=16 * 1024 * 1024, ping_interval=None
    ) as ws:
        await ws.send(json.dumps(TASK))
        async for frame in ws:
            msg = json.loads(frame)
            transcript.append(msg)
            t = msg.get("type")
            if t == "done":
                print("DONE:", msg.get("final_message", "")[:500])
                break
            if t == "error":
                print("HARNESS ERROR:", msg.get("message", "")[:500])
                break
            if t in ("log", "usage"):
                print(f"[{t}]", json.dumps(msg)[:300])
                continue
            rid = msg.get("id")
            if t == "exec":
                code, out = _run(msg["command"])
                await ws.send(json.dumps({
                    "type": "result", "id": rid, "exit_code": code,
                    "output": out, "truncated": False, "timed_out": False,
                }))
            elif t == "read_file":
                try:
                    with open(WORKDIR + msg["path"], "rb") as f:
                        data = f.read()
                    await ws.send(json.dumps({
                        "type": "result", "id": rid, "ok": True,
                        "content_b64": base64.b64encode(data).decode(),
                        "size": len(data), "truncated": False,
                    }))
                except OSError as e:
                    await ws.send(json.dumps({
                        "type": "result", "id": rid, "ok": False,
                        "error": str(e),
                    }))
            elif t == "write_file":
                import os
                path = WORKDIR + msg["path"]
                os.makedirs(os.path.dirname(path), exist_ok=True)
                data = base64.b64decode(msg.get("content_b64", ""))
                mode = "ab" if msg.get("append") else "wb"
                with open(path, mode) as f:
                    f.write(data)
                await ws.send(json.dumps({
                    "type": "result", "id": rid, "ok": True,
                    "size": len(data),
                }))
            else:
                await ws.send(json.dumps({
                    "type": "result", "id": rid, "ok": False,
                    "error": f"mock evaluator: unknown request {t}",
                }))
    with open(OUT, "w") as f:
        json.dump(transcript, f, indent=1)
    kinds = [m.get("type") for m in transcript]
    print("FRAMES:", kinds)
    print("TRANSCRIPT:", OUT)


if __name__ == "__main__":
    asyncio.run(main())
