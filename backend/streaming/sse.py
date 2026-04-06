import asyncio
import json
from typing import AsyncGenerator
from starlette.responses import StreamingResponse


async def sse_response(stream: AsyncGenerator[str, None]) -> StreamingResponse:
    async def generator():
        async for chunk in stream:
            yield chunk

    return StreamingResponse(generator(), media_type="text/event-stream")


def format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"