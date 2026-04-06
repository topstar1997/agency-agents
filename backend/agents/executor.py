import asyncio
from typing import AsyncGenerator, Literal, Optional


async def execute_agent(
    provider: Literal["anthropic", "openai"],
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 1.0,
    api_key: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    if provider == "anthropic":
        from llm.anthropic import stream_anthropic

        async for chunk in stream_anthropic(model, system_prompt, user_prompt, temperature, api_key):
            yield chunk
    elif provider == "openai":
        from llm.openai_client import stream_openai

        async for chunk in stream_openai(model, system_prompt, user_prompt, temperature, api_key):
            yield chunk
    else:
        yield f"data: ERROR: Unknown provider {provider}\n\n"