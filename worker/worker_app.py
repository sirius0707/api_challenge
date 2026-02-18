from fastapi import FastAPI
from pydantic import BaseModel
from anthropic import AsyncAnthropic
import os

app = FastAPI()

client = AsyncAnthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

class WorkerRequest(BaseModel):
    prompt: str

@app.post("/run")
async def run(req: WorkerRequest):
    full_text = ""
    async with client.messages.stream(
        model=os.getenv("CLAUDE_MODEL", "claude-sonnet-4"),
        max_tokens=1024,
        messages=[{"role": "user", "content": req.prompt}],
    ) as stream:
        async for text in stream.text_stream:
            full_text += text

    return {"output": full_text}