# Multi-Agent Orchestration Patterns Research

**Sources:** Microsoft Azure Architecture Center (AI Agent Design Patterns), Semantic Kernel Agent Framework docs, CrewAI docs, LangChain docs

## Core Orchestration Patterns

### 1. Sequential Chaining
Agent output feeds into next agent in a predefined linear pipeline. Resembles pipes-and-filters pattern.
- **Use:** Step-by-step workflows, multi-stage processing, progressive refinement (draft-review-polish)
- **Frameworks:** LangChain (LCEL), Semantic Kernel (SequentialOrchestration), CrewAI (sequential process), Microsoft Agent Framework
- **Avoid:** Parallelizable stages, early failure propagation

### 2. Parallel Execution (Concurrent)
Broadcast task to multiple agents simultaneously; aggregate results via voting/merging/LLM-synthesis.
- **Use:** Independent analysis perspectives, latency-sensitive scenarios, ensemble reasoning
- **Frameworks:** Semantic Kernel (ConcurrentOrchestration), CrewAI (hierarchical process)
- **Avoid:** Tasks requiring cumulative context, shared mutable state conflicts

### 3. Conditional Branching (Handoff/Routing)
Agent dynamically routes to specialized agent based on context. Full control transfers, one at a time.
- **Use:** Triage workflows, dynamic specialist routing, escalation chains
- **Frameworks:** Semantic Kernel (HandoffOrchestration), Microsoft Agent Framework
- **Risk:** Infinite handoff loops; requires capability-limit signals and caps

### 4. Group Chat
Multiple agents collaborate in a shared conversation thread, coordinated by a chat manager.
- **Use:** Brainstorming, consensus-building, maker-checker (evaluator-optimizer) loops
- **Human-in-loop:** Optional observer/reviewer participation; transparency/auditability
- **Limit:** ~3 agents max for effective control; conversation loops risk
- **Frameworks:** Semantic Kernel (GroupChatOrchestration)

### 5. Magentic (Task-Ledger)
Manager agent dynamically builds/refines task ledger; invokes specialists to execute subgoals.
- **Use:** Open-ended problems with no predetermined solution path, SRE incident response
- **Frameworks:** Semantic Kernel (MagenticOrchestration), MagenticOne from Microsoft Research
- **Trade-off:** Slow convergence; requires stall/loop guards

---

## Shared Context & Memory

| Approach | Implementation |
|----------|----------------|
| **Accumulated thread** | Group chat shares full conversation history |
| **State object** | Sequential passes shared state dictionary through pipeline |
| **External persistence** | Durable store for long-running workflows; resumable after interruption |
| **Context compaction** | Summarization/pruning between agents to stay within context limits |

**Key insight:** Not every agent needs full accumulated context. Use compacted summaries where sufficient.

---

## Error Handling & Retry Logic

**Reliability patterns from Azure Architecture guide:**
1. **Timeout/retry mechanisms** on agent transitions
2. **Graceful degradation** - handle one agent faulting without full cascade
3. **Output validation** before passing to next agent; halt on low-confidence/malformed output
4. **Circuit breaker** patterns for agent dependencies
5. **Iteration caps** on maker-checker loops to prevent infinite refinement
6. **Checkpoint features** for workflow recovery after interruption

**Failure modes:** distributed systems problems (node failure, network partition, message loss, cascading errors)

---

## Human-in-the-Loop Checkpoints

| Pattern | HITL Mechanism |
|---------|-----------------|
| **Group chat** | Human as observer or dynamic chat manager |
| **Maker-checker** | Mandatory reviewer approval gate; iteration cap with escalation fallback |
| **Handoff** | Human escalation when task exceeds AI scope |
| **Magentic** | Human review of task ledger before execution; approval gates for sensitive operations |
| **Scoped HITL** | Approvals per tool invocation rather than full agent output |

**Mandatory gates** make orchestration synchronous at that step; persist state to allow resumption without replay.

---

## Framework Comparison

| Framework | Strengths | Patterns Supported |
|-----------|-----------|---------------------|
| **LangChain/LangGraph** | Mature ecosystem, LCEL for pipelines | Sequential, parallel (via branches), tool-based routing |
| **Semantic Kernel** | Unified interface, event-driven Process Framework, enterprise readiness | All 5 patterns via orchestration classes |
| **CrewAI** | Role-based agents, processes (sequential/hierarchical/hybrid) | Sequential, hierarchical, flows with start/listen/router |
| **AutoGen** | ConversableAgent, group chat, code execution | Sequential chat, group chat, human participation |
| **Microsoft Agent Framework** | Direct pattern implementations, declarative workflows | All 5 + HITL built-in |

---

## Trade-off Matrix

| Pattern | Complexity | Latency | Cost | Best For |
|---------|-----------|---------|------|----------|
| Sequential | Low | Additive | Linear in steps | Deterministic pipelines |
| Concurrent | Medium | Minimal (parallel) | High (all run) | Independent analysis |
| Group chat | Medium | Variable | Moderate | Consensus, validation |
| Handoff | Medium | Variable | Linear | Dynamic routing |
| Magentic | High | Slowest | Variable/unpredictable | Open-ended problems |

---

## Implementation Recommendations

1. **Start simple:** Single agent with tools often suffices; multi-agent adds coordination overhead
2. **Match pattern to problem:** Sequential for pipelines, concurrent for parallel analysis, handoff for triage
3. **Combine patterns:** Real apps mix patterns (e.g., sequential initial processing + concurrent analysis)
4. **Enforce guards:** Timeouts, iteration caps, circuit breakers, output validation
5. **Scope HITL:** Per-tool approval for low-risk actions; full gates for sensitive operations
6. **Monitor context:** Compact accumulated context to prevent token overflow and quality degradation

---

## Unresolved Questions

- How does this repo's existing agent infrastructure map to these patterns?
- What is the team's skill level with each framework?
- Any specific enterprise requirements (security, observability, compliance) that influence pattern choice?

**Sources:** Microsoft Learn (AI Agent Design Patterns, Semantic Kernel Agent Orchestration), CrewAI docs, LangChain docs. Cross-referenced across multiple framework docs for pattern consistency.
