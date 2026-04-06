---
title: "Phase 5 - Workflow Execution Engine"
description: "Sequential chain execution with real-time progress and log console"
status: completed
priority: P1
effort: 3h
created: 2026-04-06
---

# Phase 5: Workflow Execution Engine

## Overview
- **Priority:** P1
- **Status:** pending
- Sequential chain execution: iterate nodes in topological order
- Pass output of node N as input to node N+1
- Real-time progress: highlight active node, animate executing edge
- Log console: show streaming tokens, errors, completion status
- Stop/cancel workflow capability

## Context Links
- Research: `research/multi-agent-orchestration.md` (sequential chaining)
- Depends on: Phase 3 (canvas), Phase 4 (backend execution)

## Key Insights
- Topological sort to determine execution order
- Each node's output becomes next node's input
- SSE events update Zustand store for UI reactivity
- AbortController for cancellation

## Architecture

### Execution Flow
```
1. User clicks "Run" → validate workflow has start/end
2. Topological sort nodes → get execution order
3. For each agent node:
   a. Mark node as active (isExecuting: true)
   b. Call /execute-agent with prompt
   c. Stream tokens to log console
   d. Store output as next node's input
   e. Mark node as complete
4. If error: stop execution, show error on node
5. User can cancel at any time via AbortController
```

## Related Code Files

### Files to CREATE
- `frontend/components/panels/log-console.tsx` — Bottom drawer log panel
- `frontend/lib/workflow-executor.ts` — Client-side execution engine

### Files to MODIFY
- `frontend/lib/stores/workflow-store.ts` — Add execution state
- `frontend/app/page.tsx` — Add toolbar with Run button
- `frontend/components/canvas/agent-node.tsx` — Add execution highlighting

## Implementation Steps

### 1. Update Zustand Store
```typescript
// frontend/lib/stores/workflow-store.ts
interface ExecutionLog {
  nodeId: string;
  nodeName: string;
  status: 'running' | 'complete' | 'error';
  output: string;
  timestamp: number;
}

interface WorkflowState {
  // ... existing fields
  executionLogs: ExecutionLog[];
  isRunning: boolean;
  abortController: AbortController | null;

  // New actions
  setExecuting: (nodeId: string, executing: boolean) => void;
  addLog: (log: ExecutionLog) => void;
  updateLog: (nodeId: string, update: Partial<ExecutionLog>) => void;
  setRunning: (running: boolean, abortController?: AbortController) => void;
  clearLogs: () => void;
}
```

### 2. Create Log Console
```typescript
// frontend/components/panels/log-console.tsx
'use client';

import { useState } from 'react';
import { ChevronUp, ChevronDown, Trash2, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useWorkflowStore } from '@/lib/stores/workflow-store';

export function LogConsole() {
  const [isExpanded, setIsExpanded] = useState(false);
  const { executionLogs, clearLogs, isRunning } = useWorkflowStore();

  return (
    <div className={`
      border-t bg-sidebar transition-all duration-300
      ${isExpanded ? 'h-[300px]' : 'h-[44px]'}
    `}>
      <div
        className="flex items-center justify-between px-4 h-[44px] border-b cursor-pointer"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex items-center gap-2">
          <span className="font-medium text-sm">Execution Log</span>
          {executionLogs.length > 0 && (
            <Badge variant="secondary">{executionLogs.length}</Badge>
          )}
          {isRunning && (
            <Badge variant="default" className="animate-pulse">Running</Badge>
          )}
        </div>
        <div className="flex items-center gap-1">
          <Button
            variant="ghost"
            size="icon"
            onClick={(e) => { e.stopPropagation(); clearLogs(); }}
          >
            <Trash2 className="h-4 w-4" />
          </Button>
          {isExpanded ? <ChevronDown className="h-4 w-4" /> : <ChevronUp className="h-4 w-4" />}
        </div>
      </div>

      {isExpanded && (
        <div className="h-[256px] overflow-y-auto p-4 font-mono text-sm">
          {executionLogs.length === 0 ? (
            <p className="text-muted-foreground">No execution logs yet.</p>
          ) : (
            <div className="space-y-3">
              {executionLogs.map((log, i) => (
                <div key={i} className="border rounded-lg p-3 bg-card">
                  <div className="flex items-center gap-2 mb-2">
                    <Badge
                      variant={
                        log.status === 'complete' ? 'default' :
                        log.status === 'running' ? 'secondary' : 'destructive'
                      }
                    >
                      {log.status}
                    </Badge>
                    <span className="font-medium">{log.nodeName}</span>
                    <span className="text-xs text-muted-foreground">
                      {new Date(log.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                  <pre className="whitespace-pre-wrap text-xs overflow-x-auto">
                    {log.output || (log.status === 'running' ? '...' : '')}
                  </pre>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
```

### 3. Create Workflow Executor
```typescript
// frontend/lib/workflow-executor.ts
import type { Node, Edge } from '@xyflow/react';
import type { AgentCatalog } from './agents/parser';

interface ExecutionResult {
  nodeId: string;
  output: string;
  error?: string;
}

function topologicalSort(nodes: Node[], edges: Edge[]): Node[] {
  const inDegree = new Map<string, number>();
  const adjacency = new Map<string, string[]>();

  nodes.forEach(n => {
    inDegree.set(n.id, 0);
    adjacency.set(n.id, []);
  });

  edges.forEach(e => {
    adjacency.get(e.source)?.push(e.target);
    inDegree.set(e.target, (inDegree.get(e.target) || 0) + 1);
  });

  const queue: string[] = [];
  inDegree.forEach((degree, id) => {
    if (degree === 0) queue.push(id);
  });

  const sorted: Node[] = [];
  while (queue.length > 0) {
    const id = queue.shift()!;
    const node = nodes.find(n => n.id === id);
    if (node) sorted.push(node);
    adjacency.get(id)?.forEach(target => {
      const newDegree = (inDegree.get(target) || 0) - 1;
      inDegree.set(target, newDegree);
      if (newDegree === 0) queue.push(target);
    });
  }

  return sorted;
}

export async function executeWorkflow(
  nodes: Node[],
  edges: Edge[],
  apiKey: string,
  provider: 'anthropic' | 'openai',
  onNodeStart: (nodeId: string) => void,
  onNodeComplete: (nodeId: string, output: string) => void,
  onNodeError: (nodeId: string, error: string) => void,
  onToken: (nodeId: string, token: string) => void,
  signal: AbortSignal,
): Promise<void> {
  const sortedNodes = topologicalSort(nodes, edges);
  let context = '';

  for (const node of sortedNodes) {
    if (signal.aborted) break;
    if (node.type !== 'agent') continue;

    onNodeStart(node.id);

    try {
      const response = await fetch('/api/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model: node.data.model,
          prompt: context,
          systemPrompt: node.data.systemPrompt || '',
          temperature: node.data.temperature,
          apiKey,
          provider,
        }),
        signal,
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const reader = response.body?.getReader();
      if (!reader) throw new Error('No response body');

      const decoder = new TextDecoder();
      let output = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('event: token')) {
            const data = line.replace('event: token\ndata: ', '');
            try {
              const { token } = JSON.parse(data);
              output += token;
              onToken(node.id, token);
            } catch {}
          }
        }
      }

      context = output;
      onNodeComplete(node.id, output);

    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unknown error';
      onNodeError(node.id, message);
      break;
    }
  }
}
```

### 4. Update Main Page with Toolbar
```typescript
// frontend/app/page.tsx
'use client';

import { useState } from 'react';
import { Play, Square, Settings } from 'lucide-react';
import { AgentPalette } from '@/components/panels/agent-palette';
import { WorkflowCanvas } from '@/components/canvas/workflow-canvas';
import { ConfigPanel } from '@/components/panels/config-panel';
import { LogConsole } from '@/components/panels/log-console';
import { Button } from '@/components/ui/button';
import { useWorkflowStore } from '@/lib/stores/workflow-store';
import { executeWorkflow } from '@/lib/workflow-executor';

export default function Page() {
  const [apiKey, setApiKey] = useState('');
  const [provider, setProvider] = useState<'anthropic' | 'openai'>('anthropic');
  const [model, setModel] = useState('claude-3-5-sonnet');
  const { nodes, edges, isRunning, setRunning, setExecuting, addLog, updateLog, clearLogs } = useWorkflowStore();

  const handleRun = async () => {
    if (!apiKey) {
      alert('Please enter an API key');
      return;
    }

    clearLogs();
    setRunning(true, new AbortController());

    await executeWorkflow(
      nodes, edges, apiKey, provider,
      (nodeId) => setExecuting(nodeId, true),
      (nodeId, output) => {
        setExecuting(nodeId, false);
        updateLog(nodeId, { status: 'complete', output });
      },
      (nodeId, error) => {
        setExecuting(nodeId, false);
        updateLog(nodeId, { status: 'error', output: error });
      },
      (nodeId, token) => {
        updateLog(nodeId, { output: (useWorkflowStore.getState().executionLogs.find(l => l.nodeId === nodeId)?.output || '') + token });
      },
      useWorkflowStore.getState().abortController!.signal,
    );

    setRunning(false);
  };

  const handleStop = () => {
    useWorkflowStore.getState().abortController?.abort();
    setRunning(false);
  };

  return (
    <div className="flex flex-col h-screen">
      {/* Top toolbar */}
      <div className="h-14 border-b flex items-center justify-between px-4">
        <div className="flex items-center gap-4">
          <select
            value={provider}
            onChange={e => setProvider(e.target.value as 'anthropic' | 'openai')}
            className="h-9 px-3 rounded-md border border-input bg-background text-sm"
          >
            <option value="anthropic">Anthropic</option>
            <option value="openai">OpenAI</option>
          </select>
          <select
            value={model}
            onChange={e => setModel(e.target.value)}
            className="h-9 px-3 rounded-md border border-input bg-background text-sm"
          >
            {provider === 'anthropic' ? (
              <>
                <option value="claude-3-5-sonnet">Claude 3.5 Sonnet</option>
                <option value="claude-3-opus">Claude 3 Opus</option>
              </>
            ) : (
              <>
                <option value="gpt-4o">GPT-4o</option>
                <option value="gpt-4-turbo">GPT-4 Turbo</option>
              </>
            )}
          </select>
          <input
            type="password"
            placeholder="API Key"
            value={apiKey}
            onChange={e => setApiKey(e.target.value)}
            className="h-9 px-3 w-64 rounded-md border border-input bg-background text-sm"
          />
        </div>
        <div className="flex items-center gap-2">
          {isRunning ? (
            <Button variant="destructive" onClick={handleStop}>
              <Square className="h-4 w-4 mr-1" />
              Stop
            </Button>
          ) : (
            <Button onClick={handleRun} disabled={nodes.length === 0}>
              <Play className="h-4 w-4 mr-1" />
              Run
            </Button>
          )}
        </div>
      </div>

      <div className="flex flex-1 overflow-hidden">
        <AgentPalette />
        <main className="flex-1 flex flex-col bg-background">
          <WorkflowCanvas />
          <ConfigPanel />
          <LogConsole />
        </main>
      </div>
    </div>
  );
}
```

## Todo List
- [ ] Update Zustand store with execution state
- [ ] Create `frontend/components/panels/log-console.tsx`
- [ ] Create `frontend/lib/workflow-executor.ts`
- [ ] Update `frontend/app/page.tsx` — add toolbar + Run/Stop
- [ ] Test sequential execution with 2+ nodes
- [ ] Verify streaming tokens appear in log console
- [ ] Verify node highlighting during execution
- [ ] Test stop/cancel functionality
- [ ] Verify error handling and display

## Success Criteria
- [ ] Clicking Run executes agents sequentially
- [ ] Each agent's output feeds into next agent
- [ ] Active node highlighted during execution
- [ ] Tokens stream in real-time to log console
- [ ] Errors displayed on failed nodes
- [ ] Stop button cancels execution
- [ ] Execution complete notification shown

## Risk Assessment
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Circular dependencies in graph | Low | High | Validate DAG before execution |
| Node output too large for context | Medium | Medium | Truncate or summarize between nodes |
| Execution state inconsistency | Low | Medium | Zustand transactions for atomic updates |
| Memory leak from log accumulation | Medium | Low | Limit log size or implement pagination |
