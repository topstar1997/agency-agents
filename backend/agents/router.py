from fastapi import APIRouter, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
from agents.executor import execute_agent

router = APIRouter()


class ExecuteRequest(BaseModel):
    provider: str  # "anthropic" | "openai"
    model: str
    system_prompt: str
    user_prompt: str
    temperature: float = 1.0


class ExecuteResponse(BaseModel):
    stream_url: str


@router.post("/execute")
async def execute(
    req: ExecuteRequest,
    authorization: Optional[str] = Header(None),
):
    api_key = None
    if authorization and authorization.startswith("Bearer "):
        api_key = authorization[7:]

    return StreamingResponse(
        execute_agent(req.provider, req.model, req.system_prompt, req.user_prompt, req.temperature, api_key),
        media_type="text/event-stream",
    )