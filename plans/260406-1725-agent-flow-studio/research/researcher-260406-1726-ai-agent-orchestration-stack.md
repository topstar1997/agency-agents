# AI Agent Orchestration Web UI - Tech Stack Research

## Recommendation

**Frontend:** Next.js + TypeScript + React Flow + Zustand + React Query
**Backend:** Python FastAPI + Uvicorn
**Streaming:** SSE (Server-Sent Events) via FastAPI StreamingResponse
**LLM APIs:** Anthropic + OpenAI Python SDKs

---

## Frontend Stack

| Layer | Choice | Rationale |
|-------|--------|-----------|
| Framework | Next.js 14+ (App Router) | File-based routing, API routes, React Server Components, built-in SSE support |
| Language | TypeScript | Type safety critical for complex workflow state |
| Canvas | React Flow v12 (`@xyflow/react`) | MIT license, 35.9K stars, production-proven at Stripe/Typeform/Zapier, custom nodes/edges, good perf |
| State (local) | Zustand + Immer | Minimal boilerplate, immutable updates, scales to complex workflow state |
| State (server) | TanStack Query (React Query) | Caching, optimistic updates, automatic refetching for agent status |
| Styling | Tailwind CSS | Rapid UI development, works natively with React Flow custom nodes |

**Alternatives considered:**
- Vue: Smaller ecosystem for LLM integration, fewer React Flow equivalents
- GoJS: Proprietary license ($590+), overkill feature set
- D3: Too low-level; React Flow provides sufficient abstraction

---

## Backend Stack

| Layer | Choice | Rationale |
|-------|--------|-----------|
| Framework | FastAPI (Python) | Async-native, native SSE/WebSocket support, Pydantic validation |
| Server | Uvicorn / FastAPI Standard | ASGI server, streaming responses, WebSocket support built-in |
| LLM SDKs | Anthropic + OpenAI Python | Official SDKs, streaming support, async clients |
| Agent Frameworks | LangChain or direct API | Depends on complexity needed; direct API gives more control |
| Caching | Redis | Conversation context, agent memory, workflow state persistence |

**Why Python over Node.js:**
- Python dominates AI/ML ecosystem (LangChain, LlamaIndex, HuggingFace all Python-first)
- Rich async LLM client libraries
- FastAPI's streaming story is excellent for SSE

---

## Streaming Architecture

```
Frontend (React)          Backend (FastAPI)            LLM APIs
     │                         │                          │
     │──── POST /run-agent ───▶│                          │
     │                         │──── Anthropic API ───────▶│
     │                         │◀─── SSE stream ──────────│
     │◀─── SSE event ──────────│                          │
     │ (token by token)        │                          │
```

**SSE vs WebSockets:**
- SSE sufficient: unidirectional (server → client), simpler, works over HTTP/2
- WebSockets only if bidirectional communication required
- FastAPI `StreamingResponse` handles SSE natively

---

## State Management for Complex Workflows

**Workflow State (Zustand store):**
```
nodes: WorkflowNode[]        // Canvas nodes
edges: WorkflowEdge[]        // Canvas edges
activeAgent: string          // Currently executing agent
conversationHistory: Message[] // Full context
agentMemory: Map<string, any> // Per-agent memory
```

**Per-agent context:** Stored in Redis with TTL, loaded on agent execution.

**React Flow state:** React Flow manages its own internal state; Zustand mirrors relevant portions for serialization/persistence.

---

## LLM Integration Patterns

1. **Conversation context:** Append to message array, trim to model context window
2. **Agent memory:** Redis hash per agent session, summarize on overflow
3. **Streaming:** Iterate `client.messages.stream()` → send SSE events
4. **Multi-agent:** Sequential execution via FastAPI background tasks; parallel via asyncio.gather

---

## Trade-off Matrix

| Dimension | Next.js+React Flow | Vue+VeGraph | Django+Custom |
|-----------|-------------------|-------------|---------------|
| Canvas maturity | ★★★★★ | ★★★ | ★★ |
| AI ecosystem | ★★★★★ | ★★★ | ★★★★ |
| TypeScript support | ★★★★★ | ★★★ | ★★★ |
| Streaming ease | ★★★★ | ★★★ | ★★★★★ |
| Learning curve | ★★★ | ★★★ | ★★ |

---

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| React Flow v12 breaking changes | Lock to minor version, test upgrades in CI |
| SSE reconnection on network loss | React Query retry, client-side buffering |
| Context window overflow | Implement summarization strategy early |
| Python GIL blocking | Use Uvicorn with `--workers N`, async LLM calls release GIL |

---

## Unresolved Questions

1. **Persistence layer:** PostgreSQL vs SQLite for workflow storage?
2. **Multi-user isolation:** Need per-user Redis namespaces or separate DB?
3. **Agent framework:** LangChain abstractions vs direct API (more control vs convenience)?
4. **Authentication:** OAuth provider integration needed?
