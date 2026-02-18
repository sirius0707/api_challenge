from __future__ import annotations

import base64
import json
import os
import uuid
from pathlib import Path

import pandas as pd
from anthropic import Anthropic


def emit(event: str, data: dict):
    print(json.dumps({"event": event, "data": data}, ensure_ascii=False), flush=True)


def analyze_csv_in_container(file_paths: list[str]) -> dict:
    # Use first file
    if not file_paths:
        raise RuntimeError("no file provided")
    p = Path(file_paths[0])
    df = pd.read_csv(p)
    return {"columns": list(df.columns), "row_count": len(df)}


def main():
    payload_b64 = os.getenv("PAYLOAD_B64", "")
    if not payload_b64:
        emit("response.failed", {"error": "PAYLOAD_B64 missing"})
        return

    payload = json.loads(base64.b64decode(payload_b64).decode("utf-8"))
    response_id = payload.get("response_id") or str(uuid.uuid4())

    emit("response.in_progress", {"response_id": response_id})

    # Tool path: only analyze_csv (Phase 4 tool) for now
    tools = payload.get("tools") or []
    container_files = payload.get("_container_files") or []

    if tools:
        for t in tools:
            name = t.get("name")
            if name == "analyze_csv":
                item_id = str(uuid.uuid4())
                emit("response.output_item.added", {
                    "item": {
                        "id": item_id,
                        "type": "function_call",
                        "status": "in_progress",
                        "name": "analyze_csv",
                        "arguments": t.get("parameters") or {},
                    }
                })
                result = analyze_csv_in_container(container_files)
                emit("response.output_item.completed", {"item_id": item_id, "result": result})

                msg_id = str(uuid.uuid4())
                emit("response.output_item.added", {
                    "item": {
                        "id": msg_id,
                        "type": "message",
                        "status": "completed",
                        "role": "assistant",
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                })
                emit("response.completed", {"response_id": response_id})
                return

    # Default LLM path
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    model = os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-latest")
    if not api_key:
        emit("response.failed", {"error": "ANTHROPIC_API_KEY missing", "response_id": response_id})
        return

    client = Anthropic(api_key=api_key)
    text = payload.get("input") or ""

    resp = client.messages.create(
        model=model,
        max_tokens=512,
        messages=[{"role": "user", "content": text}],
    )

    out = resp.content[0].text
    msg_id = str(uuid.uuid4())
    emit("response.output_item.added", {
        "item": {
            "id": msg_id,
            "type": "message",
            "status": "completed",
            "role": "assistant",
            "content": out,
        }
    })
    emit("response.completed", {"response_id": response_id})


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        emit("response.failed", {"error": str(e)})
