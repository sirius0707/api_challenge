# API Challenge

A containerized AI agent orchestration system built with FastAPI that manages Claude AI interactions through isolated Docker containers. This project provides a robust API for handling AI responses with tool execution, file management, and streaming capabilities.

## Overview

This system creates isolated execution environments for each AI request, allowing secure and scalable processing of AI tasks with tool use, file handling, and structured output schemas.

### Key Features

- **Containerized Execution**: Each request runs in an isolated Docker container
- **Server-Sent Events (SSE)**: Real-time streaming of AI responses
- **Tool Integration**: Support for custom tool definitions and execution
- **File Management**: Upload and reference files in AI requests
- **State Management**: Track response status through defined states
- **Resource Limits**: Configure CPU and memory limits for containers
- **Retry Logic**: Built-in retry mechanisms for robust execution
- **Schema Validation**: Support for structured output schemas

## Architecture

### Core Components

1. **FastAPI Application** (`main.py`)
   - RESTful API endpoints for file uploads and response creation
   - SSE streaming for real-time updates
   - Response retrieval

2. **Container Orchestrator** (`orchestrator.py`)
   - Manages Docker container lifecycle
   - Creates per-request workspaces
   - Handles file mounting and environment setup
   - Streams NDJSON events from worker containers

3. **Storage Layer** (`storage.py`)
   - File upload management
   - Response state persistence
   - Metadata tracking

4. **Schema Definitions** (`schemas.py`)
   - Request/response models using Pydantic
   - Tool definitions
   - Polymorphic item types (messages, function calls, reasons)

5. **State Machine** (`state_machine.py`)
   - Response state tracking (QUEUED, IN_PROGRESS, COMPLETED, FAILED)
   - Item state management

6. **Worker Components** (`worker/`)
   - Executes within Docker containers
   - Processes Claude API requests
   - Handles tool execution

## API Endpoints

### POST `/v1/files`

Upload files to be used in AI requests.

**Request:**
- Multipart form data with file

**Response:**
```json
{
  "id": "file_uuid",
  "filename": "example.csv",
  "content_type": "text/csv",
  "path": "/path/to/file"
}
```

### POST `/v1/responses`

Create a new AI response request with streaming output.

**Request Body:**
```json
{
  "input": "Your prompt here",
  "tools": [
    {
      "type": "function",
      "name": "tool_name",
      "parameters": {
        "file_id": "file_uuid"
      }
    }
  ],
  "output_schema": {
    "type": "object",
    "properties": {}
  },
  "stream": true,
  "mcp_servers": []
}
```

**Response:**
- Server-Sent Events stream with real-time updates
- Events: `response.started`, `response.item_added`, `response.completed`, `response.failed`, etc.

### GET `/v1/responses/{response_id}`

Retrieve the current state of a response.

**Response:**
```json
{
  "id": "response_uuid",
  "status": "completed",
  "output": [
    {
      "id": "item_uuid",
      "type": "message",
      "status": "completed",
      "role": "assistant",
      "content": "Response text"
    }
  ]
}
```

## Configuration

Set the following environment variables:

```bash
# Claude API Configuration
ANTHROPIC_API_KEY=your_api_key
CLAUDE_MODEL=claude-3-5-sonnet-latest

# Worker Container Configuration
WORKER_IMAGE=api_challenge_worker:latest
WORKER_NETWORK=optional_docker_network
WORKER_TIMEOUT_S=120
WORKER_MEM_LIMIT=512m
WORKER_CPU_QUOTA=100000  # microseconds per period
```

## Installation & Setup

### Prerequisites

- Python 3.9+
- Docker
- Docker SDK for Python

### Install Dependencies

```bash
pip install fastapi uvicorn pydantic docker python-multipart
```

### Build Worker Image

```bash
docker build -t api_challenge_worker:latest ./worker
```

### Run the API Server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Project Structure

```
api_challenge/
├── main.py                 # FastAPI application entry point
├── orchestrator.py         # Container orchestration logic
├── schemas.py             # Pydantic data models
├── storage.py             # File and response storage
├── state_machine.py       # State management
├── config.py              # Configuration settings
├── tools.py               # Tool definitions
├── tool_executor.py       # Tool execution logic
├── errors.py              # Custom error definitions
├── retry.py               # Retry logic
├── validation.py          # Input validation
├── sse.py                 # Server-Sent Events formatting
├── event_mapper.py        # Event mapping utilities
├── claude_executor.py     # Claude API integration
├── fake_agent.py          # Testing utilities
├── worker/                # Worker container code
├── data/                  # Runtime data storage
│   ├── files/            # Uploaded files
│   └── runs/             # Per-request workspaces
├── body*.json            # Example request bodies
└── test.csv              # Test data
```

## Response States

- `QUEUED`: Request accepted and queued
- `IN_PROGRESS`: Container is processing the request
- `COMPLETED`: Successfully completed
- `FAILED`: Execution failed
- `CANCELLED`: Request was cancelled

## Item Types

### Message Item
```json
{
  "type": "message",
  "role": "assistant",
  "content": "Response text",
  "status": "completed"
}
```

### Function Call Item
```json
{
  "type": "function_call",
  "name": "tool_name",
  "arguments": {},
  "result": null,
  "status": "in_progress"
}
```

### Reason Item
```json
{
  "type": "reason",
  "summary": "Reasoning explanation",
  "status": "completed"
}
```

## Example Usage

### Upload a File
```bash
curl -X POST http://localhost:8000/v1/files \
  -F "file=@data.csv"
```

### Create a Response with Tool
```bash
curl -X POST http://localhost:8000/v1/responses \
  -H "Content-Type: application/json" \
  -d @body_tool.json
```

### Stream Response
```bash
curl -N http://localhost:8000/v1/responses \
  -H "Content-Type: application/json" \
  -d '{"input": "Hello, analyze this data", "stream": true}'
```

## Security Considerations

- Container isolation provides security boundaries
- Resource limits prevent resource exhaustion
- File uploads are stored in controlled directories
- Each request gets a unique workspace

## Development

### Error Handling

The system includes custom error types in `errors.py` for:
- Validation errors
- Container execution errors
- Timeout errors
- Tool execution errors

### Retry Logic

Configurable retry mechanisms in `retry.py` for:
- API call failures
- Transient errors
- Network issues

## License

This project is provided as-is for the API challenge.

## Notes

- Ensure Docker daemon is running before starting the API
- The worker image must contain `/app/runner.py`
- Workspace directories are created in `./data/runs/`
- Uploaded files are stored in `./data/files/`