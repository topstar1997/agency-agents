---
title: "Phase 3 - Visual Canvas"
description: "Build React Flow canvas with custom nodes, drag-drop, and config panel"
status: completed
priority: P1
effort: 4h
created: 2026-04-06
---

# Phase 3: Visual Canvas

## Overview
- **Priority:** P1
- **Status:** pending
- Setup React Flow canvas with custom node types
- Implement AgentNode, ToolNode, StartNode, EndNode
- Build drag-from-palette → drop-on-canvas
- Slide-out config panel on node click
- Canvas toolbar: zoom, fit, minimap, export

## Context Links
- Research: `research/agent-orchestration-ui-patterns.md`
- Depends on: Phase 2 (agent catalog registry)

## Key Insights
- React Flow manages own internal state; Zustand mirrors for serialization
- Custom nodes need handle refs for edge connections
- Config panel slides from right on node selection

## Architecture

### Node Types
```typescript
// frontend/lib/canvas/node-definitions.ts
import { AgentNode } from '@/components/canvas/agent-node';
import { ToolNode } from '@/components/canvas/tool-node';
import { ControlNode } from '@/components/canvas/control-node';

export const nodeTypes = {
  agent: AgentNode,
  tool: ToolNode,
  start: ControlNode,
  end: ControlNode,
};

export const defaultNodeData = {
  agent: { model: 'claude-3-5-sonnet', temperature: 0.7, systemPrompt: '' },
  tool: { toolName: '', toolParams: {} },
  start: {},
  end: {},
};
```

## Related Code Files

### Files to CREATE
- `frontend/lib/canvas/node-definitions.ts` — Node type registry
- `frontend/components/canvas/workflow-canvas.tsx` — React Flow wrapper
- `frontend/components/canvas/agent-node.tsx` — Agent node component
- `frontend/components/canvas/tool-node.tsx` — Tool node component
- `frontend/components/canvas/control-node.tsx` — Start/End nodes
- `frontend/components/canvas/workflow-edge.tsx` — Custom edge
- `frontend/components/panels/config-panel.tsx` — Slide-out config
- `frontend/lib/stores/workflow-store.ts` — Zustand store

### Files to MODIFY
- `frontend/app/page.tsx` — Add canvas layout

## Implementation Steps

### 1. Create Zustand Store
```typescript
// frontend/lib/stores/workflow-store.ts
import { create } from 'zustand';
import { immer } from 'zustand/middleware/immer';
import type { Node, Edge } from '@xyflow/react';

interface WorkflowState {
  nodes: Node[];
  edges: Edge[];
  selectedNodeId: string | null;
  isRunning: boolean;
  activeAgentId: string | null;

  // Actions
  addNode: (node: Node) => void;
  updateNode: (id: string, data: Partial<Node['data']>) => void;
  removeNode: (id: string) => void;
  setNodes: (nodes: Node[]) => void;
  setEdges: (edges: Edge[]) => void;
  selectNode: (id: string | null) => void;
  setRunning: (running: boolean) => void;
  setActiveAgent: (id: string | null) => void;
}

export const useWorkflowStore = create<WorkflowState>()(
  immer((set) => ({
    nodes: [],
    edges: [],
    selectedNodeId: null,
    isRunning: false,
    activeAgentId: null,

    addNode: (node) => set((state) => {
      state.nodes.push(node);
    }),

    updateNode: (id, data) => set((state) => {
      const node = state.nodes.find(n => n.id === id);
      if (node) Object.assign(node.data, data);
    }),

    removeNode: (id) => set((state) => {
      state.nodes = state.nodes.filter(n => n.id !== id);
      state.edges = state.edges.filter(e => e.source !== id && e.target !== id);
    }),

    setNodes: (nodes) => set((state) => {
      state.nodes = nodes;
    }),

    setEdges: (edges) => set((state) => {
      state.edges = edges;
    }),

    selectNode: (id) => set((state) => {
      state.selectedNodeId = id;
    }),

    setRunning: (running) => set((state) => {
      state.isRunning = running;
    }),

    setActiveAgent: (id) => set((state) => {
      state.activeAgentId = id;
    }),
  }))
);
```

### 2. Create Agent Node Component
```typescript
// frontend/components/canvas/agent-node.tsx
import { memo } from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';
import { Badge } from '@/components/ui/badge';
import type { AgentCatalog } from '@/lib/agents/parser';

interface AgentNodeData {
  agent: AgentCatalog;
  model: string;
  temperature: number;
  systemPrompt: string;
}

export const AgentNode = memo(function AgentNode({ data, selected }: NodeProps) {
  const { agent, model, temperature } = data as AgentNodeData;

  return (
    <div className={`
      px-4 py-3 rounded-lg border-2 min-w-[180px]
      bg-card text-card-foreground shadow-md
      ${selected ? 'border-primary' : 'border-border'}
      ${data.isExecuting ? 'ring-2 ring-primary animate-pulse' : ''}
    `}>
      <Handle type="target" position={Position.Top} className="w-16 h-1" />

      <div className="flex items-center gap-2">
        <span className="text-lg">{agent?.emoji || '🤖'}</span>
        <div className="min-w-0">
          <div className="font-medium truncate">{agent?.name || 'Agent'}</div>
          <div className="text-xs text-muted-foreground truncate">
            {agent?.specialty || model}
          </div>
        </div>
      </div>

      <div className="mt-2 flex items-center gap-1.5">
        <Badge variant="outline" className="text-xs">
          {model}
        </Badge>
        <Badge variant="secondary" className="text-xs">
          {temperature}
        </Badge>
      </div>

      <Handle type="source" position={Position.Bottom} className="w-16 h-1" />
    </div>
  );
});
```

### 3. Create Control Node (Start/End)
```typescript
// frontend/components/canvas/control-node.tsx
import { memo } from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';

interface ControlNodeData {
  label: string;
  variant: 'start' | 'end';
}

export const ControlNode = memo(function ControlNode({ data }: NodeProps) {
  const { label, variant } = data as ControlNodeData;
  const isStart = variant === 'start';

  return (
    <div className={`
      px-4 py-2 rounded-full border-2 min-w-[80px] text-center
      ${isStart ? 'bg-green-500/10 border-green-500 text-green-600' : 'bg-red-500/10 border-red-500 text-red-600'}
    `}>
      <Handle type={isStart ? 'source' : 'target'} position={isStart ? Position.Bottom : Position.Top} />
      <span className="font-medium text-sm">{label}</span>
    </div>
  );
});
```

### 4. Create Workflow Edge
```typescript
// frontend/components/canvas/workflow-edge.tsx
import { BaseEdge, EdgeLabelRenderer, getBezierPath, type EdgeProps } from '@xyflow/react';

export function WorkflowEdge({
  id, sourceX, sourceY, targetX, targetY,
  sourcePosition, targetPosition, selected, data,
}: EdgeProps) {
  const [path, labelX, labelY] = getBezierPath({
    sourceX, sourceY, sourcePosition, targetX, targetY, targetPosition,
  });

  return (
    <>
      <BaseEdge
        id={id}
        path={path}
        className={selected ? 'stroke-primary' : 'stroke-muted'}
        style={{
          strokeWidth: 2,
          strokeDasharray: data?.isExecuting ? '5,5' : undefined,
        }}
      />
      <EdgeLabelRenderer>
        <div
          style={{
            position: 'absolute',
            transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
            pointerEvents: 'all',
          }}
        >
          {data?.isExecuting && (
            <div className="w-2 h-2 rounded-full bg-primary animate-bounce" />
          )}
        </div>
      </EdgeLabelRenderer>
    </>
  );
}
```

### 5. Create Workflow Canvas
```typescript
// frontend/components/canvas/workflow-canvas.tsx
'use client';

import { useCallback, useRef } from 'react';
import {
  ReactFlow, Background, Controls, MiniMap,
  addEdge, useNodesState, useEdgesState,
  type Connection, type OnConnect, type Node,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import { nodeTypes } from '@/lib/canvas/node-definitions';
import { useWorkflowStore } from '@/lib/stores/workflow-store';
import { WorkflowEdge } from './workflow-edge';
import { AgentNode } from './agent-node';
import { ToolNode } from './tool-node';
import { ControlNode } from './control-node';

const edgeTypes = { workflow: WorkflowEdge };

const defaultEdgeOptions = {
  type: 'workflow',
  animated: false,
};

export function WorkflowCanvas() {
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const { nodes, edges, setNodes, setEdges, addNode, selectNode } = useWorkflowStore();

  const onConnect: OnConnect = useCallback((connection: Connection) => {
    setEdges(addEdge({ ...connection, type: 'workflow' }, edges));
  }, [edges, setEdges]);

  const onDragOver = useCallback((event: React.DragEvent) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'copy';
  }, []);

  const onDrop = useCallback((event: React.DragEvent) => {
    event.preventDefault();

    const agentData = event.dataTransfer.getData('application/agent');
    if (!agentData) return;

    const agent = JSON.parse(agentData);
    const bounds = reactFlowWrapper.current?.getBoundingClientRect();
    if (!bounds) return;

    const position = {
      x: event.clientX - bounds.left - 90,
      y: event.clientY - bounds.top - 40,
    };

    const newNode: Node = {
      id: `${agent.id}-${Date.now()}`,
      type: 'agent',
      position,
      data: {
        agent,
        model: 'claude-3-5-sonnet',
        temperature: 0.7,
        systemPrompt: '',
        isExecuting: false,
      },
    };

    addNode(newNode);
  }, [addNode]);

  const onNodeClick = useCallback((_: React.MouseEvent, node: Node) => {
    selectNode(node.id);
  }, [selectNode]);

  return (
    <div ref={reactFlowWrapper} className="flex-1 h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={setNodes}
        onEdgesChange={setEdges}
        onConnect={onConnect}
        onDragOver={onDragOver}
        onDrop={onDrop}
        onNodeClick={onNodeClick}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        defaultEdgeOptions={defaultEdgeOptions}
        fitView
        snapToGrid
        snapGrid={[15, 15]}
      >
        <Background />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  );
}
```

### 6. Create Config Panel
```typescript
// frontend/components/panels/config-panel.tsx
'use client';

import { X, Settings2 } from 'lucide-react';
import { Sheet, SheetContent, SheetHeader, SheetTitle } from '@/components/ui/sheet';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Slider } from '@/components/ui/slider';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useWorkflowStore } from '@/lib/stores/workflow-store';

const MODELS = [
  { value: 'claude-3-5-sonnet', label: 'Claude 3.5 Sonnet' },
  { value: 'claude-3-opus', label: 'Claude 3 Opus' },
  { value: 'gpt-4o', label: 'GPT-4o' },
  { value: 'gpt-4-turbo', label: 'GPT-4 Turbo' },
];

export function ConfigPanel() {
  const { nodes, selectedNodeId, selectNode, updateNode, removeNode } = useWorkflowStore();
  const selectedNode = nodes.find(n => n.id === selectedNodeId);
  const isOpen = !!selectedNode;

  if (!selectedNode) return null;

  const handleSave = (field: string, value: unknown) => {
    updateNode(selectedNodeId!, { [field]: value });
  };

  return (
    <Sheet open={isOpen} onOpenChange={(open) => !open && selectNode(null)}>
      <SheetContent className="w-[400px] sm:w-[540px]">
        <SheetHeader>
          <SheetTitle className="flex items-center gap-2">
            <Settings2 className="h-5 w-5" />
            {selectedNode.data.agent?.name || 'Node Configuration'}
          </SheetTitle>
        </SheetHeader>

        <div className="mt-6 space-y-6">
          <div className="space-y-2">
            <Label>Model</Label>
            <div className="flex flex-wrap gap-2">
              {MODELS.map(m => (
                <Badge
                  key={m.value}
                  variant={selectedNode.data.model === m.value ? 'default' : 'outline'}
                  className="cursor-pointer"
                  onClick={() => handleSave('model', m.value)}
                >
                  {m.label}
                </Badge>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label>Temperature: {selectedNode.data.temperature}</Label>
            <Slider
              value={[selectedNode.data.temperature]}
              min={0}
              max={2}
              step={0.1}
              onValueChange={([v]) => handleSave('temperature', v)}
            />
          </div>

          <div className="space-y-2">
            <Label>System Prompt</Label>
            <Textarea
              value={selectedNode.data.systemPrompt || ''}
              onChange={e => handleSave('systemPrompt', e.target.value)}
              placeholder="Additional context for this agent..."
              rows={6}
            />
          </div>

          <div className="pt-4 border-t">
            <Button
              variant="destructive"
              className="w-full"
              onClick={() => {
                removeNode(selectedNodeId!);
                selectNode(null);
              }}
            >
              Remove Node
            </Button>
          </div>
        </div>
      </SheetContent>
    </Sheet>
  );
}
```

### 7. Update Main Page
```typescript
// frontend/app/page.tsx
import { AgentPalette } from '@/components/panels/agent-palette';
import { WorkflowCanvas } from '@/components/canvas/workflow-canvas';
import { ConfigPanel } from '@/components/panels/config-panel';

export default function Page() {
  return (
    <div className="flex h-screen">
      <AgentPalette />
      <main className="flex-1 flex flex-col bg-background">
        <WorkflowCanvas />
        <ConfigPanel />
      </main>
    </div>
  );
}
```

## Todo List
- [ ] Create `frontend/lib/stores/workflow-store.ts` — Zustand store
- [ ] Create `frontend/lib/canvas/node-definitions.ts` — Node type registry
- [ ] Create `frontend/components/canvas/agent-node.tsx`
- [ ] Create `frontend/components/canvas/tool-node.tsx`
- [ ] Create `frontend/components/canvas/control-node.tsx`
- [ ] Create `frontend/components/canvas/workflow-edge.tsx`
- [ ] Create `frontend/components/canvas/workflow-canvas.tsx`
- [ ] Create `frontend/components/panels/config-panel.tsx`
- [ ] Update `frontend/app/page.tsx` — integrate canvas + palette + config
- [ ] Test drag-drop from palette to canvas
- [ ] Test edge creation between nodes
- [ ] Test config panel opens on node click

## Success Criteria
- [ ] Canvas renders with React Flow
- [ ] Agent nodes can be dragged from palette to canvas
- [ ] Nodes can be connected with edges
- [ ] Clicking a node opens config panel
- [ ] Config changes persist to Zustand store
- [ ] Canvas has zoom, fit, minimap, controls
- [ ] Start/End control nodes available
