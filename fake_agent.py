import asyncio
import uuid
from schemas import ResponseCreateRequest
from errors import SchemaValidationError, ToolExecutionError
from tool_executor import ToolExecutor


async def fake_agent_runner(request: ResponseCreateRequest, tool_executor: ToolExecutor):
    yield {"event": "response.in_progress", "data": {}}

    await asyncio.sleep(0.2)

    if request.tools:
        tool = request.tools[0]
        try:
            result = await tool_executor.execute(tool.name, tool.parameters or {})
            yield {
                "event": "response.output_text.delta",
                "data": {"delta": str(result)},
            }
        except ToolExecutionError as e:
            raise

    else:
        yield {
            "event": "response.output_text.delta",
            "data": {"delta": "No tool used"},
        }

    await asyncio.sleep(0.2)
    yield {"event": "response.completed", "data": {}}
