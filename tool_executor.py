# ToDo: in cotainer
import random
from errors import ToolExecutionError
from retry import retry_async


class ToolExecutor:
    async def execute(self, tool_name: str, parameters: dict):
        async def _run():
            if random.random() < 0.5:
                raise ToolExecutionError("Simulated transient tool failure")
            return {"result": f"Tool {tool_name} executed", "parameters": parameters}

        return await retry_async(_run, retries=3, retry_exceptions=(ToolExecutionError,))
