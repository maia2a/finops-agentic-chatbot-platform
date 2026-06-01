# ADR 002: LangGraph for Agent Orchestration

## Status
Accepted

## Context
FinOps chatbot requires explicit stages: routing, retrieval, tools, evaluation, actions, fallback.

## Decision
Use LangGraph `StateGraph` with conditional edges.

## Consequences
- Each step is testable and observable
- Clear decision routing vs opaque chains
- Trade-off: more boilerplate than a single ReAct loop, but better for enterprise auditability
