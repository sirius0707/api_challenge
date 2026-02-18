from __future__ import annotations
from typing import Optional, List, Dict, Any, Literal, Union
from pydantic import BaseModel, Field
from state_machine import ResponseState, ItemState

# Tool definitions
class ToolDefinition(BaseModel):
    type: str
    name: str
    parameters: Optional[Dict[str, Any]] = None

# Polymorphic Items
class BaseItem(BaseModel):
    id: str
    type: Literal["message", "function_call", "reason"]
    status: ItemState


class MessageItem(BaseItem):
    type: Literal["message"] = "message"
    role: Literal["assistant", "user", "system"] = "assistant"
    content: str = ""


class FunctionCallItem(BaseItem):
    type: Literal["function_call"] = "function_call"
    name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    result: Optional[Any] = None


class ReasonItem(BaseItem):
    type: Literal["reason"] = "reason"
    summary: str


ResponseItem = Union[MessageItem, FunctionCallItem, ReasonItem]


# Request / Response
class ResponseCreateRequest(BaseModel):
    input: Optional[str] = None
    tools: Optional[List[ToolDefinition]] = None
    output_schema: Optional[Dict[str, Any]] = None
    stream: Optional[bool] = False
    mcp_servers: Optional[List[Dict[str, Any]]] = None


class ResponseObject(BaseModel):
    id: str
    status: ResponseState
    output: List[ResponseItem] = Field(default_factory=list)
