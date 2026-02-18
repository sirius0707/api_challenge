from __future__ import annotations

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
import uuid

from schemas import ResponseCreateRequest, ResponseObject
from state_machine import ResponseState
from storage import save_uploaded_file, put_response, get_response, get_file_metadata
from sse import format_sse
from orchestrator import PerRequestContainerOrchestrator, ContainerLimits

app = FastAPI()

@app.post("/v1/files")
async def upload_file(file: UploadFile = File(...)):
    return save_uploaded_file(
        filename=file.filename,
        content_type=file.content_type,
        file_obj=file.file,
    )

a@app.post("/v1/responses")
async def create_response(req: ResponseCreateRequest):
    response_id = str(uuid.uuid4())

    resp = ResponseObject(
        id=response_id,
        status=ResponseState.QUEUED,
        output=[],
    )
    put_response(resp)

    # Gather file paths referenced by tools (Phase 7: mount/copy into request workspace)
    file_paths: list[str] = []
    if req.tools:
        for t in req.tools:
            params = t.parameters or {}
            if "file_id" in params:
                meta = get_file_metadata(params["file_id"])
                if meta and meta.get("path"):
                    file_paths.append(meta["path"])

    orchestrator = PerRequestContainerOrchestrator(
        image=os.getenv("WORKER_IMAGE", "api_challenge_worker:latest"),
        network=os.getenv("WORKER_NETWORK") or None,
        timeout_s=int(os.getenv("WORKER_TIMEOUT_S", "120")),
        limits=ContainerLimits(
            mem_limit=os.getenv("WORKER_MEM_LIMIT"),
            cpu_quota=int(os.getenv("WORKER_CPU_QUOTA")) if os.getenv("WORKER_CPU_QUOTA") else None,
        ),
    )

    async def run_stream():
        try:
            # Worker emits NDJSON events; we forward as SSE.
            async for obj in orchestrator.stream_run(
                response_id=response_id,
                payload=req.model_dump(),
                file_paths=file_paths,
            ):
                ev = obj.get("event")
                data = obj.get("data") or {}
                if not ev:
                    continue
                yield format_sse(ev, data)

            yield "event: done\ndata: [DONE]\n\n"

        except Exception as e:
            # Keep error semantics simple for now.
            yield format_sse("response.failed", {"error": str(e), "response_id": response_id})
            yield "event: done\ndata: [DONE]\n\n"

    return StreamingResponse(run_stream(), media_type="text/event-stream")


@app.get("/v1/responses/{response_id}")
def get_response_route(response_id: str):
    resp = get_response(response_id)
    if not resp:
        raise HTTPException(status_code=404, detail="Not found")
    return resp
