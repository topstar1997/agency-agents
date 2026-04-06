---
title: "Phase 2 - Agent Catalog"
description: "Build agent catalog browser with markdown parser and searchable palette"
status: completed
priority: P1
effort: 3h
created: 2026-04-06
---

# Phase 2: Agent Catalog

## Overview
- **Priority:** P1
- **Status:** pending
- Build markdown parser for `.md` agent files
- Create agent registry from existing agents
- Build Agent Palette sidebar with search/filter
- Display agent cards with name, division, description

## Context Links
- Research: `research/ai-agent-orchestration-stack.md`
- Depends on: Phase 1 (project setup)

## Key Insights
- Agent markdown files contain frontmatter + structured sections
- 144+ agents need efficient parsing at startup (not per-request)
- Division categories: Engineering, Marketing, Sales, Strategy, Specialized

## Requirements

### Agent Catalog Interface
```typescript
interface AgentCatalog {
  id: string;           // slug from filename
  name: string;         // from frontmatter
  division: string;      // Engineering | Marketing | Sales | etc.
  specialty: string;    // short specialty line
  description: string;  // core mission paragraph
  whenToUse: string;    // when to use this agent
  filePath: string;     // path to source .md file
  color: string;        // from frontmatter
  emoji: string;        // from frontmatter
}
```

### API Endpoint
```
GET /api/agents
Response: AgentCatalog[]

GET /api/agents?division=Engineering
Response: AgentCatalog[] (filtered)
```

### Agent Palette UI
- Left sidebar (280px width)
- Search input at top
- Filter tabs by division
- Scrollable agent cards
- Drag handle on each card

## Related Code Files

### Files to CREATE
- `frontend/lib/agents/parser.ts` — Parse .md files → AgentCatalog[]
- `frontend/lib/agents/registry.ts` — Agent metadata registry
- `frontend/app/api/agents/route.ts` — GET /api/agents endpoint
- `frontend/components/panels/agent-palette.tsx` — Palette sidebar UI

### Files to MODIFY
- `frontend/app/page.tsx` — Import AgentPalette

## Implementation Steps

### 1. Create Markdown Parser
```typescript
// frontend/lib/agents/parser.ts
import fs from 'fs';
import path from 'path';
import matter from 'gray-matter';

export function parseAgentMarkdown(filePath: string): AgentCatalog {
  const content = fs.readFileSync(filePath, 'utf-8');
  const { data, content: body } = matter(content);

  // Extract first paragraph as description
  const paragraphs = body.trim().split('\n\n');
  const description = paragraphs.find(p => p.length > 50) || '';

  return {
    id: path.basename(filePath, '.md'),
    name: data.name || path.basename(filePath, '.md'),
    division: data.division || 'General',
    specialty: data.description || '',
    description: description.replace(/^#.*\n/, '').trim(),
    whenToUse: data.whenToUse || '',
    filePath,
    color: data.color || 'blue',
    emoji: data.emoji || '🤖',
  };
}

export function parseAllAgents(agentsDir: string): AgentCatalog[] {
  const files = glob.sync(`${agentsDir}/**/*.md`);
  return files.map(parseAgentMarkdown);
}
```

### 2. Create Agent Registry
```typescript
// frontend/lib/agents/registry.ts
import { AgentCatalog } from './parser';

let cachedAgents: AgentCatalog[] | null = null;

export async function getAgentRegistry(): Promise<AgentCatalog[]> {
  if (cachedAgents) return cachedAgents;

  const response = await fetch('/api/agents');
  cachedAgents = await response.json();
  return cachedAgents;
}

export function filterByDivision(agents: AgentCatalog[], division: string): AgentCatalog[] {
  if (division === 'all') return agents;
  return agents.filter(a => a.division === division);
}

export function searchAgents(agents: AgentCatalog[], query: string): AgentCatalog[] {
  const q = query.toLowerCase();
  return agents.filter(a =>
    a.name.toLowerCase().includes(q) ||
    a.description.toLowerCase().includes(q) ||
    a.specialty.toLowerCase().includes(q)
  );
}
```

### 3. Create API Route
```typescript
// frontend/app/api/agents/route.ts
import { NextResponse } from 'next/server';
import path from 'path';
import { parseAllAgents } from '@/lib/agents/parser';

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const division = searchParams.get('division');

  const agentsDir = path.join(process.cwd(), '..', 'specialized');
  let agents = parseAllAgents(agentsDir);

  if (division && division !== 'all') {
    agents = agents.filter(a => a.division === division);
  }

  return NextResponse.json(agents);
}
```

### 4. Build Agent Palette Component
```typescript
// frontend/components/panels/agent-palette.tsx
'use client';

import { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Search, GripVertical } from 'lucide-react';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Card } from '@/components/ui/card';
import type { AgentCatalog } from '@/lib/agents/parser';

const DIVISIONS = ['all', 'Engineering', 'Marketing', 'Sales', 'Strategy', 'Specialized'];

export function AgentPalette() {
  const [search, setSearch] = useState('');
  const [division, setDivision] = useState('all');

  const { data: agents = [] } = useQuery({
    queryKey: ['agents', division],
    queryFn: () => fetch(`/api/agents?division=${division}`).then(r => r.json()),
  });

  const filtered = useMemo(() => {
    if (!search) return agents;
    const q = search.toLowerCase();
    return agents.filter((a: AgentCatalog) =>
      a.name.toLowerCase().includes(q) ||
      a.description.toLowerCase().includes(q)
    );
  }, [agents, search]);

  return (
    <div className="w-[280px] border-r bg-sidebar flex flex-col h-full">
      <div className="p-3 border-b">
        <div className="relative">
          <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search agents..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="pl-8"
          />
        </div>
      </div>

      <div className="flex gap-1 p-2 border-b overflow-x-auto">
        {DIVISIONS.map(d => (
          <Badge
            key={d}
            variant={division === d ? 'default' : 'secondary'}
            className="cursor-pointer capitalize"
            onClick={() => setDivision(d)}
          >
            {d}
          </Badge>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto p-2 space-y-2">
        {filtered.map((agent: AgentCatalog) => (
          <Card
            key={agent.id}
            className="p-3 cursor-grab hover:bg-accent transition-colors"
            draggable
            onDragStart={(e) => {
              e.dataTransfer.setData('application/agent', JSON.stringify(agent));
              e.dataTransfer.effectAllowed = 'copy';
            }}
          >
            <div className="flex items-start gap-2">
              <GripVertical className="h-4 w-4 mt-0.5 text-muted-foreground flex-shrink-0" />
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  <span>{agent.emoji}</span>
                  <span className="font-medium truncate">{agent.name}</span>
                </div>
                <p className="text-xs text-muted-foreground truncate mt-0.5">
                  {agent.specialty}
                </p>
              </div>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
```

### 5. Update Main Page
```typescript
// frontend/app/page.tsx
import { AgentPalette } from '@/components/panels/agent-palette';

export default function Page() {
  return (
    <div className="flex h-screen">
      <AgentPalette />
      <main className="flex-1 bg-background">
        {/* Canvas will go here in Phase 3 */}
        <div className="flex items-center justify-center h-full text-muted-foreground">
          Drop agents here to build workflow
        </div>
      </main>
    </div>
  );
}
```

## Todo List
- [ ] Create `frontend/lib/agents/parser.ts` — markdown parser
- [ ] Create `frontend/lib/agents/registry.ts` — registry utilities
- [ ] Create `frontend/app/api/agents/route.ts` — GET /api/agents
- [ ] Create `frontend/components/panels/agent-palette.tsx` — sidebar UI
- [ ] Update `frontend/app/page.tsx` — import palette
- [ ] Test agent listing with 144+ agents
- [ ] Verify search and filter work

## Success Criteria
- [ ] `/api/agents` returns all 144+ parsed agents
- [ ] Palette displays agents grouped by division
- [ ] Search filters agents by name/description
- [ ] Division tabs filter correctly
- [ ] Agent cards are draggable (drag data set)
- [ ] No runtime errors on page load
- [ ] 3 pre-built templates serializable to JSON and loadable onto canvas

## Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| 144+ files parsing slow | Medium | Low | Cache parsed result, load once at startup |
| Missing frontmatter fields | Medium | Low | Provide defaults, log warnings |
| Markdown structure inconsistent | Medium | Medium | Validate required fields, skip invalid |
