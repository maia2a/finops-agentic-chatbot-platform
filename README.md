# FinOps Agentic Chatbot Platform

Plataforma de chatbot **agentic** para **FinOps** e **cloud cost optimization**, simulando um ambiente enterprise onde analistas perguntam sobre custos cloud, anomalias, budgets, recursos caros e recomendações de otimização.

## Links

| Recurso | URL |
|---------|-----|
| **Production API** | `https://finops-agentic-chatbot.onrender.com` *(configure após deploy)* |
| **Swagger Docs** | `https://finops-agentic-chatbot.onrender.com/docs` |
| **GitHub Repository** | `https://github.com/SEU_USUARIO/finops-agentic-chatbot-platform` |

> Após deploy no Render + Neon, substitua as URLs acima no README e em `PUBLIC_API_URL`.

---

## 1. Visão geral

O usuário (analista FinOps / cloud engineer) conversa com um chatbot que transforma perguntas em ações:

`user input → intent classification → retrieval → SQL/tool call → reasoning → answer → recommendation/ticket/audit log`

**Stack:** Python 3.12 · FastAPI · LangGraph · LangChain · ChromaDB · PostgreSQL · SQLAlchemy · Pydantic · Docker · Pytest · GitHub Actions

---

## 2. Arquitetura

```mermaid
flowchart LR
    Client --> FastAPI
    FastAPI --> LangGraph
    LangGraph --> Router
    LangGraph --> RAG[ChromaDB RAG]
    LangGraph --> Tools[FinOps Tools]
    Tools --> PostgreSQL
    RAG --> PostgreSQL
    LangGraph --> Actions[Tickets / Recommendations]
    Actions --> PostgreSQL
```

```
src/
  main.py, config.py
  api/routes/          # HTTP endpoints
  domain/
    chat/              # Chat service
    finops/            # SQL models & repository
    agents/            # LangGraph workflow
    rag/               # Chunking, embeddings, retrieval
  tools/               # Callable FinOps tools
  integrations/llm/    # mock | openai | claude
  database/            # SQLAlchemy, seed
  shared/              # logging, security, errors
```

---

## 3. Fluxo agentic detalhado

| Etapa | Responsabilidade |
|-------|------------------|
| **Query Analyzer** | Extrai `provider` e `month` da pergunta |
| **Intent Router** | Regras + LLM → intent FinOps |
| **Retriever** | RAG com filtro de metadata (`provider`, `policy_type`) |
| **Tool Executor** | Chama tools SQL (spend, anomaly, budgets, etc.) |
| **Answer Generator** | Resposta estruturada + LLM grounded |
| **Response Evaluator** | Score heurístico da resposta |
| **Action Dispatcher** | Cria `optimization_recommendations` + ticket simulado |
| **Fallback Handler** | Quando RAG não retorna contexto útil |

**Por que LangGraph?** Grafos explícitos permitem *branching* auditável (ex.: fallback vs answer), latência por nó e replay — superior a um único chain opaco para ambientes enterprise.

**Por que FastAPI?** OpenAPI nativo (`/docs`), validação Pydantic, DI para sessões DB, performance e ecossistema maduro para APIs de produção.

---

## 4. Exemplo de chatbot flow

**Request:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id":"session_123","message":"Why did AWS spend increase last month?"}'
```

**Response:**
```json
{
  "answer": "AWS spend for 2025-05 was $81,300 (+15.0% vs prior month). Anomaly detected: true. Top services: Amazon EC2: $48,300, ...",
  "intent": "cost_anomaly_analysis",
  "tools_used": ["detect_cost_anomaly", "list_top_cost_services"],
  "retrieved_sources": [{"content": "...", "metadata": {"doc_id": "cost_anomaly_policy"}}],
  "downstream_actions": [{"type": "ticket", "ticket_id": "FINOPS-..."}],
  "agent_run_id": "run_...",
  "evaluation_score": 0.85,
  "fallback_used": false
}
```

---

## 5. SQL schema

| Tabela | Propósito |
|--------|-----------|
| `cloud_accounts` | Contas cloud demo |
| `cloud_services` | Serviços (EC2, RDS, S3…) |
| `cloud_resources` | Recursos com tags / idle flag |
| `cost_records` | Custos mensais por serviço |
| `budgets` | Budgets por serviço/equipe |
| `resource_owners` | Ownership / team |
| `optimization_recommendations` | Output-to-action persistido |
| `chatbot_sessions` | Histórico de mensagens |
| `agent_runs` | Trace do workflow agentic |
| `tool_calls` | Log de invocações de tools |
| `rag_documents` / `rag_chunks` | Corpus FinOps |
| `evaluation_results` | Scores de avaliação |
| `prompt_versions` | Prompt management versionado |

---

## 6. RAG strategy

- **Documentos:** políticas FinOps em `data/rag_documents/`
- **Chunking:** por seção semântica (headers markdown)
- **Vector store:** ChromaDB com embeddings (`sentence-transformers` ou hash determinístico em test)
- **Metadata filtering:** `provider`, `policy_type`, `doc_id`
- **Fallback:** se vector search vazio → `fallback_prompt` + resposta segura

### Trade-offs: FAISS vs ChromaDB vs pgvector

| | FAISS | ChromaDB | pgvector |
|---|-------|----------|----------|
| **Setup** | Mínimo | Médio | Requer extensão PG |
| **Metadata filters** | Manual | Nativo | SQL + JSON |
| **ACID com custos** | Não | Não | Sim |
| **Escala MVP** | Excelente | Excelente | Melhor pós-MVP |

**Escolha MVP:** ChromaDB — filtros de metadata e persistência local com baixo atrito.

---

## 7. Tools disponíveis

| Tool | Descrição |
|------|-----------|
| `get_monthly_cloud_spend` | Total USD por provider/mês |
| `list_top_cost_services` | Top N serviços por custo |
| `detect_cost_anomaly` | MoM % change > 10% |
| `get_resource_owner` | Owner/team por `resource_id` |
| `list_untagged_resources` | Recursos sem tags obrigatórias |
| `create_optimization_ticket` | Ticket simulado `FINOPS-*` |

Cada tool possui schemas Pydantic, logs estruturados e testes em `tests/test_tools.py`.

---

## 8. Prompt management

Prompts em `prompts/*.txt` e versionados em `prompt_versions` (DB).

| Prompt | Uso |
|--------|-----|
| `system_prompt` | Persona FinOps + anti-injection |
| `routing_prompt` | Classificação de intent |
| `rag_answer_prompt` | Geração grounded |
| `evaluation_prompt` | Scoring |
| `fallback_prompt` | Contexto insuficiente |

**Atualização segura:** criar nova versão via `PromptManager.save_prompt()`, ativar gradualmente, rodar `POST /evaluations/run`, comparar scores antes de desativar versão anterior.

---

## 9. Evaluation strategy

Golden questions em `evaluation/golden_questions.json`:

- tool selection accuracy
- context relevance
- groundedness
- completeness
- fallback correctness

```bash
curl -X POST http://localhost:8000/evaluations/run
```

---

## 10. Observability

- `request_id` / `agent_run_id` via context vars
- Logs JSON (`structlog`): intent, tools, latência por step, chunk count, fallback
- Persistência em `agent_runs` e `tool_calls`

**Evolução:** exportar spans para **OpenTelemetry** (FastAPI + SQLAlchemy instrumentação) e dashboards em Grafana/Datadog.

---

## 11. Security considerations

- Sanitização de input + bloqueio de padrões de prompt injection
- Contexto RAG em bloco `<untrusted_retrieved_context>`
- Validação Pydantic em API e tools
- Rate limit conceitual por `X-Client-Id` / IP
- `.env.example` sem secrets; logs sem PII sensível

---

## 12. Como rodar local (macOS / fish)

```fish
python -m venv .venv
source .venv/bin/activate.fish
pip install -r requirements.txt
cp .env.example .env
# Subir Postgres local ou usar SQLite:
# set -x DATABASE_URL sqlite:///./finops.db
uvicorn src.main:app --reload
```

Swagger: http://localhost:8000/docs

---

## 13. Como rodar com Docker

```fish
docker compose up --build
```

API: http://localhost:8000 · Postgres: `localhost:5432`

---

## Endpoints

| Method | Path | Descrição |
|--------|------|-----------|
| GET | `/health` | Health check |
| POST | `/chat` | Chat agentic |
| GET | `/sessions/{session_id}` | Histórico |
| GET | `/agent-runs` | Runs recentes |
| GET | `/tool-calls` | Log de tools |
| GET | `/recommendations` | Recomendações |
| GET | `/rag/documents` | Docs indexados |
| POST | `/rag/reindex` | Rebuild vector index |
| GET | `/evaluations` | Resultados |
| POST | `/evaluations/run` | Rodar golden set |
| GET | `/docs` | Swagger UI |

---

## ADRs

- [ADR 001: FastAPI](docs/adr/001-fastapi-stack.md)
- [ADR 002: LangGraph](docs/adr/002-langgraph-orchestration.md)
- [ADR 003: ChromaDB](docs/adr/003-chromadb-vector-store.md)

## Apresentação

Roteiro técnico: [docs/presentation.md](docs/presentation.md)

## License

MIT
