from dataclasses import dataclass
from typing import AsyncIterator
from schemas import MessageItem
from state_machine import ItemState


@dataclass
class OpenResponseEvent:
    name: str
    data: dict


async def map_sdk_stream_to_open_events(response_id: str, item: MessageItem, sdk_stream: AsyncIterator[str]):
    # response level start
    yield OpenResponseEvent("response.in_progress", {"response_id": response_id})

    # new item registered
    yield OpenResponseEvent(
        "response.output_item.added",
        {
            "response_id": response_id,
            "item": item.model_dump(),
        },
    )

    # stream deltas
    async for chunk in sdk_stream:
        item.content += chunk
        yield OpenResponseEvent(
            "response.output_text.delta",
            {
                "response_id": response_id,
                "item_id": item.id,
                "delta": chunk,
            },
        )

    # mark item complete
    item.status = ItemState.COMPLETED

    yield OpenResponseEvent(
        "response.output_item.completed",
        {
            "response_id": response_id,
            "item_id": item.id,
        },
    )

    # response completed
    yield OpenResponseEvent(
        "response.completed",
        {"response_id": response_id},
    )