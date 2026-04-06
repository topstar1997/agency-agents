---
title: "Phase 1 - Project Setup"
description: "Initialize Next.js frontend + FastAPI backend with dependencies"
status: completed
priority: P1
effort: 2h
created: 2026-04-06
---

# Phase 1: Project Setup

## Overview
- **Priority:** P1
- **Status:** pending
- Initialize Next.js app with TypeScript, Tailwind, shadcn/ui
- Setup FastAPI backend with project structure
- Configure API proxy (Next.js → FastAPI dev server)
- Install all dependencies

## Architecture

### Frontend Structure
```
frontend/
├── app/
│   ├── page.tsx                    # Main canvas page
│   ├── layout.tsx
│   └── api/
│       ├── agents/route.ts         # GET /api/agents
│       └── execute/route.ts        # POST /api/execute
├── components/
│   ├── canvas/
│   ├── panels/
│   └── ui/
├── lib/
│   ├── agents/
│   ├── canvas/
│   └── stores/
└── package.json
```

### Backend Structure
```
backend/
├── main.py                         # FastAPI app entry
├── agents/
│   ├── router.py                   # /agents endpoint
│   └── executor.py                 # LLM execution engine
├── streaming/
│   └── sse.py                      # SSE utilities
├── llm/
│   ├── anthropic.py
│   └── openai.py
└── requirements.txt
```

## Requirements

### Frontend Dependencies
```json
{
  "@xyflow/react": "^12.0.0",
  "zustand": "^4.5.0",
  "@tanstack/react-query": "^5.0.0",
  "tailwindcss": "^3.4.0",
  "class-variance-authority": "^0.7.0",
  "clsx": "^2.1.0",
  "tailwind-merge": "^2.3.0",
  "lucide-react": "^0.400.0",
  "gray-matter": "^4.0.3"
}
```

### Backend Dependencies
```
fastapi>=0.110.0
uvicorn[standard]>=0.27.0
anthropic>=0.25.0
openai>=1.30.0
python-multipart>=0.0.9
sse-starlette>=2.0.0
pydantic>=2.6.0
```

## Implementation Steps

### 1. Initialize Next.js App
```bash
cd /Users/ethan/agency-agents
npx create-next-app@latest frontend \
  --typescript --tailwind --eslint \
  --app --src-dir=false --import-alias="@/*" \
  --no-git --use-npm
```

### 2. Setup shadcn/ui
```bash
cd frontend
npx shadcn@latest init \
  --defaults --style=default --base-color=slate
npx shadcn@latest add button card input textarea \
  slider dropdown-menu dialog sheet separator badge
```

### 3. Install React Flow, Zustand, TanStack Query
```bash
cd frontend
npm install @xyflow/react zustand @tanstack/react-query
```

### 4. Create FastAPI Backend
```bash
mkdir -p backend/agents backend/streaming backend/llm
touch backend/__init__.py backend/agents/__init__.py
touch backend/streaming/__init__.py backend/llm/__init__.py
```

### 5. Create Backend Requirements
```bash
cat > backend/requirements.txt << 'EOF'
fastapi>=0.110.0
uvicorn[standard]>=0.27.0
anthropic>=0.25.0
openai>=1.30.0
python-multipart>=0.0.9
sse-starlette>=2.0.0
pydantic>=2.6.0
EOF
```

### 6. Configure Next.js API Proxy (next.config.mjs)
```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://localhost:8000/:path*',
      },
    ];
  },
};
export default nextConfig;
```

### 7. Verify Both Servers Start
```bash
# Terminal 1: Backend
cd backend && python -m uvicorn main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend && npm run dev
```

## Todo List
- [ ] Initialize Next.js app with TypeScript + Tailwind
- [ ] Setup shadcn/ui components
- [ ] Install @xyflow/react, zustand, @tanstack/react-query
- [ ] Create FastAPI backend directory structure
- [ ] Create requirements.txt with LLM SDKs
- [ ] Configure API proxy in next.config.mjs
- [ ] Verify both servers start without errors

## Success Criteria
- `npm run dev` starts Next.js on port 3000
- `uvicorn main:app --reload` starts FastAPI on port 8000
- `/api/agents` proxies to FastAPI backend
- No TypeScript errors in frontend
- All imports resolve correctly

## Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| React Flow v12 types incompatible | Low | Medium | Check version compatibility early |
| Next.js proxy config issues | Low | Low | Test proxy immediately after setup |
| shadcn/ui CLI changes | Medium | Low | Use specific version flags |
