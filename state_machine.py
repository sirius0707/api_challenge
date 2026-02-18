from enum import Enum
from errors import StateTransitionError


class ResponseState(str, Enum):
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class ItemState(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


ALLOWED_RESPONSE_TRANSITIONS = {
    ResponseState.QUEUED: {ResponseState.IN_PROGRESS},
    ResponseState.IN_PROGRESS: {ResponseState.COMPLETED, ResponseState.FAILED},
    ResponseState.COMPLETED: set(),
    ResponseState.FAILED: set(),
}


ALLOWED_ITEM_TRANSITIONS = {
    ItemState.IN_PROGRESS: {ItemState.COMPLETED, ItemState.FAILED},
    ItemState.COMPLETED: set(),
    ItemState.FAILED: set(),
}


def transition_response(current: ResponseState, new: ResponseState) -> ResponseState:
    if new not in ALLOWED_RESPONSE_TRANSITIONS[current]:
        raise StateTransitionError(f"Illegal response transition {current} -> {new}")
    return new


def transition_item(current: ItemState, new: ItemState) -> ItemState:
    if new not in ALLOWED_ITEM_TRANSITIONS[current]:
        raise StateTransitionError(f"Illegal item transition {current} -> {new}")
    return new