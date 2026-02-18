from enum import Enum
from pydantic import BaseModel


class ErrorCode(str, Enum):
    INTERNAL_ERROR = "internal_error"
    SCHEMA_VALIDATION_FAILED = "schema_validation_failed"
    TOOL_EXECUTION_FAILED = "tool_execution_failed"
    TIMEOUT = "timeout"
    DEPENDENCY_MISSING = "dependency_missing"


class OpenResponseError(BaseModel):
    code: ErrorCode
    message: str
    details: dict | None = None


class AgentError(Exception):
    code: ErrorCode = ErrorCode.INTERNAL_ERROR

    def __init__(self, message: str, *, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class StateTransitionError(AgentError):
    pass


class SchemaValidationError(AgentError):
    code = ErrorCode.SCHEMA_VALIDATION_FAILED


class ToolExecutionError(AgentError):
    code = ErrorCode.TOOL_EXECUTION_FAILED


class ExecutionTimeoutError(AgentError):
    code = ErrorCode.TIMEOUT


class DependencyNotInstalledError(AgentError):
    code = ErrorCode.DEPENDENCY_MISSING