from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator, Dict, Optional
import asyncio
import base64
import json
import os
import uuid

import docker


@dataclass
class ContainerLimits:
    cpu_quota: Optional[int] = None  # microseconds of CPU time per period
    mem_limit: Optional[str] = None  # e.g. "512m"


class PerRequestContainerOrchestrator:
    """Contract:
    - Creates per-request workspace directory
    - Copies referenced files into workspace
    - Starts container with workspace mounted
    - Streams NDJSON events from container logs
    - Always removes container

    Worker image must include /app/runner.py.
    """

    def __init__(
        self,
        *,
        image: str = "api_challenge_worker:latest",
        network: Optional[str] = None,
        timeout_s: int = 120,
        limits: Optional[ContainerLimits] = None,
    ):
        self.image = image
        self.network = network
        self.timeout_s = timeout_s
        self.limits = limits or ContainerLimits()
        self.client = docker.from_env()

    def _mk_workspace(self, response_id: str) -> Path:
        base = Path("./data") / "runs" / response_id
        (base / "files").mkdir(parents=True, exist_ok=True)
        return base

    def _copy_file_into_workspace(self, src_path: str, workspace: Path) -> str:
        src = Path(src_path)
        dst = workspace / "files" / src.name
        dst.write_bytes(src.read_bytes())
        return str(Path("/workspace/files") / src.name)

    async def stream_run(self, *, response_id: str, payload: Dict[str, Any], file_paths: list[str]) -> AsyncIterator[Dict[str, Any]]:
        workspace = self._mk_workspace(response_id)

        container_file_paths = []
        for p in file_paths:
            container_file_paths.append(self._copy_file_into_workspace(p, workspace))

        payload = dict(payload)
        payload["_container_files"] = container_file_paths

        payload_b64 = base64.b64encode(json.dumps(payload, ensure_ascii=False).encode("utf-8")).decode("ascii")

        mounts = {
            str(workspace.resolve()): {"bind": "/workspace", "mode": "rw"},
        }

        # Docker SDK is blocking; run in thread executor.
        loop = asyncio.get_running_loop()

        def _start_container():
            kwargs = {
                "image": self.image,
                "command": ["python", "-u", "/app/runner.py"],
                "detach": True,
                "environment": {
                    "PAYLOAD_B64": payload_b64,
                    "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY", ""),
                    "CLAUDE_MODEL": os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-latest"),
                },
                "volumes": mounts,
                "remove": False,
            }
            if self.network:
                kwargs["network"] = self.network
            if self.limits.mem_limit:
                kwargs["mem_limit"] = self.limits.mem_limit
            if self.limits.cpu_quota:
                kwargs["cpu_quota"] = self.limits.cpu_quota
            return self.client.containers.run(**kwargs)

        container = await loop.run_in_executor(None, _start_container)

        try:
            # Stream logs for up to timeout_s.
            # Worker emits NDJSON lines: {"event": "...", "data": {...}}
            start = loop.time()

            def _iter_logs():
                return container.logs(stream=True, follow=True)

            log_iter = await loop.run_in_executor(None, _iter_logs)

            while True:
                if loop.time() - start > self.timeout_s:
                    raise TimeoutError("container execution timeout")

                # read one line (blocking) in thread
                def _next_line():
                    return next(log_iter)

                try:
                    raw = await loop.run_in_executor(None, _next_line)
                except StopIteration:
                    break

                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue

                try:
                    obj = json.loads(line)
                except Exception:
                    # ignore non-JSON noise
                    continue

                yield obj

        finally:
            def _cleanup():
                try:
                    container.remove(force=True)
                except Exception:
                    pass
            await loop.run_in_executor(None, _cleanup)