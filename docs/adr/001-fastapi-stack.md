# ADR 001: FastAPI as API Framework

## Status
Accepted

## Context
We need OpenAPI/Swagger, async-ready HTTP layer, Pydantic validation, and fast iteration for a portfolio-grade FinOps chatbot.

## Decision
Use FastAPI with Pydantic v2 and Uvicorn.

## Consequences
- Automatic `/docs` for interviews and demos
- Strong request/response contracts
- Easy dependency injection for DB sessions
- Trade-off: team must understand async/sync boundary when adding heavy CPU work (embeddings)
