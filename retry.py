import asyncio
from typing import Callable, Awaitable, Type


async def retry_async(
    func: Callable[[], Awaitable[object]],
    *,
    retries: int = 3,
    base_delay: float = 0.5,
    retry_exceptions: tuple[Type[BaseException], ...] = (Exception,),
):
    last_exc: BaseException | None = None
    for attempt in range(retries):
        try:
            return await func()
        except retry_exceptions as e:
            last_exc = e
            if attempt == retries - 1:
                raise
            await asyncio.sleep(base_delay * (2**attempt))
    if last_exc:
        raise last_exc