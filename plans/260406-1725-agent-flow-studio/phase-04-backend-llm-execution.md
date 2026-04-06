---
title: "Phase 4 - Backend LLM Execution"
description: "FastAPI endpoints with SSE streaming for Anthropic and OpenAI"
status: completed
priority: P1
effort: 3h
created: 2026-04-06
---

# Phase 4: Backend LLM Execution

## Overview
- **Priority:** P1
- **Status:** pending
- FastAPI endpoint: POST /execute-agent
- SSE streaming response for token-by-token output
- Support Anthropic Claude API (streaming)
- Support OpenAI GPT API (streaming)
- Error handling: timeout, rate limit, invalid API key

## Context Links
- Research: `research/ai-agent-orchestration-stack.md` (streaming architecture)
- Depends on: Phase 1 (backend setup)

## Key Insights
- SSE sufficient: unidirectional server→client, simpler than WebSockets
- Iterate `client.messages.stream()` → send SSE events
- Each SSE event contains one token

## Architecture
```
Frontend (React)          Backend (FastAPI)            LLM APIs
     │                         │                          │
     │──── POST /execute ─────▶│                          │
     │                         │──── Anthropic API ───────▶│
     │                         │◀─── SSE stream ──────────│
     │◀─── SSE event ──────────│                          │
     │ (token by token)        │                          │
```

## API Endpoints

### POST /execute-agent
```typescript
// Request
interface ExecuteRequest {
  model: 'claude-3-5-sonnet' | 'claude-3-opus' | 'gpt-4o' | 'gpt-4-turbo';
  prompt: string;
  systemPrompt?: string;
  temperature?: number;
  apiKey: string;
  provider: 'anthropic' | 'openai';
}

// Response: SSE stream
// event: token
// data: { token: string, done: boolean }

// event: error
// data: { error: string, code: string }
```

## Related Code Files

### Files to CREATE
- `backend/main.py` — FastAPI app entry
- `backend/agents/router.py` — /execute-agent endpoint
- `backend/agents/executor.py` — LLM execution logic
- `backend/streaming/sse.py` — SSE utilities
- `backend/llm/anthropic.py` — Anthropic client wrapper
- `backend/llm/openai.py` — OpenAI client wrapper
- `frontend/app/api/execute/route.ts` — Proxy endpoint

## Implementation Steps

### 1. Create SSE Utilities
```python
# backend/streaming/sse.py
import asyncio
import json
from typing import AsyncGenerator
from starlette.events import EventSourceResponse
from sse_starlette import EventSourceResponse as SSEResponse

async def token_generator(stream):
    """Yield tokens from a streaming response."""
    async for event in stream:
        if event.type == "content_block_delta":
            yield {
                "event": "token",
                "data": json.dumps({"token": event.delta.text, "done": False})
            }
        elif event.type == "message_stop":
            yield {
                "event": "done",
                "data": json.dumps({"done": True})
            }

def create_sse_response(stream) -> SSEResponse:
    """Create SSE response from a streaming LLM response."""
    return SSEResponse(token_generator(stream))
```

### 2. Create Anthropic Client
```python
# backend/llm/anthropic.py
import anthropic
from typing import AsyncGenerator

class AnthropicClient:
    def __init__(self, api_key: str):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)

    async def stream(
        self,
        prompt: str,
        system_prompt: str = "",
        model: str = "claude-3-5-sonnet-20240620",
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncGenerator[str, None]:
        async with self.client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            async for event in stream:
                if event.type == "content_block_delta":
                    yield event.delta.text
                elif event.type == "message_stop":
                    break
```

### 3. Create OpenAI Client
```python
# backend/llm/openai.py
import openai
from typing import AsyncGenerator

class OpenAIClient:
    def __init__(self, api_key: str):
        self.client = openai.AsyncOpenAI(api_key=api_key)

    async def stream(
        self,
        prompt: str,
        system_prompt: str = "",
        model: str = "gpt-4o",
        temperature: float = 0.7,
    ) -> AsyncGenerator[str, None]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        stream = await self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            stream=True,
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
```

### 4. Create Executor
```python
# backend/agents/executor.py
import asyncio
from typing import AsyncGenerator
from backend.llm.anthropic import AnthropicClient
from backend.llm.openai import OpenAIClient

class AgentExecutor:
    PROVIDER_MAP = {
        'anthropic': AnthropicClient,
        'openai': OpenAIClient,
    }

    def __init__(self, provider: str, api_key: str):
        client_class = self.PROVIDER_MAP.get(provider)
        if not client_class:
            raise ValueError(f"Unknown provider: {provider}")
        self.client = client_class(api_key)

    async def execute(
        self,
        prompt: str,
        system_prompt: str = "",
        model: str = "claude-3-5-sonnet",
        temperature: float = 0.7,
    ) -> AsyncGenerator[str, None]:
        async for token in self.client.stream(
            prompt=prompt,
            system_prompt=system_prompt,
            model=model,
            temperature=temperature,
        ):
            yield token
```

### 5. Create Router
```python
# backend/agents/router.py
import asyncio
import json
from typing import Optional
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from backend.agents.executor import AgentExecutor
from backend.streaming.sse import create_sse_response

router = APIRouter(prefix="/agents", tags=["agents"])

class ExecuteRequest(BaseModel):
    model: str
    prompt: str
    systemPrompt: Optional[str] = ""
    temperature: float = 0.7
    apiKey: str
    provider: str

@router.post("/execute")
async def execute_agent(request: ExecuteRequest):
    try:
        executor = AgentExecutor(
            provider=request.provider,
            api_key=request.apiKey,
        )

        async def event_generator():
            try:
                async for token in executor.execute(
                    prompt=request.prompt,
                    system_prompt=request.systemPrompt or "",
                    model=request.model,
                    temperature=request.temperature,
                ):
                    yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"
                yield f"event: done\ndata: {json.dumps({'done': True})}\n\n"
            except Exception as e:
                yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

### 6. Create Main App
```python
# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.agents.router import router as agents_router

app = FastAPI(title="Agent Flow Studio API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents_router)

@app.get("/health")
async def health():
    return {"status": "ok"}
```

### 7. Create Frontend Proxy Route
```typescript
// frontend/app/api/execute/route.ts
import { NextResponse, type NextRequest } from 'next/server';

export async function POST(request: NextRequest) {
  const body = await request.json();

  const response = await fetch('http://localhost:8000/agents/execute', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  return new NextResponse(response.body, {
    status: response.status,
    headers: {
      'Content-Type': 'text/event-stream',
      'Cache-Control': 'no-cache',
      'Connection': 'keep-alive',
    },
  });
}
```

## Todo List
- [ ] Create `backend/streaming/sse.py` — SSE utilities
- [ ] Create `backend/llm/anthropic.py` — Anthropic client
- [ ] Create `backend/llm/openai.py` — OpenAI client
- [ ] Create `backend/agents/executor.py` — Execution engine
- [ ] Create `backend/agents/router.py` — API router
- [ ] Create `backend/main.py` — FastAPI app
- [ ] Create `frontend/app/api/execute/route.ts` — Proxy
- [ ] Test Anthropic streaming
- [ ] Test OpenAI streaming
- [ ] Verify error handling works

## Success Criteria
- [ ] POST /agents/execute returns SSE stream
- [ ] Tokens stream in real-time
- [ ] Error events sent on failure
- [ ] Works with valid/invalid API keys
- [ ] Frontend proxy forwards SSE correctly
- [ ] Health endpoint returns ok

## Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| LLM API rate limits | Medium | Medium | Return 429 with retry-after |
| API key invalid | Low | Low | Clear error message to client |
| Stream interruption | Medium | Low | Client reconnects with last token |
| Context window overflow | Medium | Medium | Limit max_tokens on request |
