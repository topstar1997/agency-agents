import os
import asyncio
from anthropic import AsyncAnthropic
from typing import AsyncGenerator, Optional


async def stream_anthropic(
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 1.0,
    max_tokens: int = 4096,
    api_key: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    key = api_key or os.getenv("ANTHROPIC_API_KEY", "")
    client = AsyncAnthropic(api_key=key)

    async with client.messages.stream(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    ) as stream:
        async for text in stream.text_stream:
            yield f"data: {text}\n\n"
        yield "data: [DONE]\n\n"