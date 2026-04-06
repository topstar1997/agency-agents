---
title: "Agent Flow Studio - Visual AI Agent Orchestration"
description: "Web UI for visual workflow builder with 144+ AI agents, drag-drop canvas, and sequential LLM execution"
status: completed
priority: P1
effort: 5 phases
branch: main
tags: [nextjs, react-flow, fastapi, sse, ai-agents, orchestration]
created: 2026-04-06
---

# Agent Flow Studio - Implementation Plan

## Overview
Visual web UI for building AI agent workflows. Connect LLMs, browse agent catalog, drag-drop canvas, execute sequential chains with streaming output.

## Architecture
```
frontend (Next.js 14) ←→ backend (FastAPI) ←→ LLM APIs (Anthropic, OpenAI)
```

## Phases

| # | Phase | Status | Key Deliverables |
|---|-------|--------|------------------|
| 1 | Project Setup | pending | Next.js app, FastAPI backend, API proxy, dependencies |
| 2 | Agent Catalog | pending | Markdown parser, agent registry, palette sidebar |
| 3 | Visual Canvas | pending | React Flow canvas, custom nodes, drag-drop, config panel |
| 4 | Backend LLM Execution | pending | SSE streaming, Anthropic/OpenAI support |
| 5 | Workflow Execution | pending | Sequential chain, real-time progress, log console |

## File Ownership (Parallel Phases)
- **Phase 2**: `frontend/lib/agents/*`, `frontend/app/api/agents/route.ts`
- **Phase 3**: `frontend/components/canvas/*`, `frontend/components/panels/*`, `frontend/lib/stores/*`
- **Phase 4**: `backend/*` (isolated)
- **Phase 5**: `frontend/app/api/execute/route.ts`, `frontend/lib/stores/*`

## Dependencies
- Phase 2 unblocks: Phase 3 (needs agent registry)
- Phase 3 blocks: Phase 5 (needs canvas)
- Phase 4 blocks: Phase 5 (needs execution endpoint)

## Risks
1. React Flow v12 custom node typing complexity → Mitigation: strict TypeScript types
2. SSE reconnection on network loss → Mitigation: React Query retry
3. 144+ agents parsing performance → Mitigation: build registry at startup, cache

## Success Criteria
- [ ] Browse 144+ agents in sidebar
- [ ] Drag agent onto canvas, configure, connect
- [ ] Execute chain, see streaming output
- [ ] Sequential execution: output of node N → input of node N+1
- [ ] Canvas state persists in session

## Unresolved Questions
- Auth/persistence scope deferred to future phase
- No parallel execution in v1 (scope constraint)
