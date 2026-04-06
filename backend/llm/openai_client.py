import os
import asyncio
import openai
from typing import AsyncGenerator, Optional

client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY", ""))


async def stream_openai(
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 1.0,
    api_key: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    key = api_key or os.getenv("OPENAI_API_KEY", "")
    client = openai.AsyncOpenAI(api_key=key)

    stream = await client.chat.completions.create(
        model=model,
        temperature=temperature,
        stream=True,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    async for chunk in stream:
        if chunk.choices[0].delta.content:
            yield f"data: {chunk.choices[0].delta.content}\n\n"
    yield "data: [DONE]\n\n"