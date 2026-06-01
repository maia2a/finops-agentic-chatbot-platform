# Roteiro de Apresentação Técnica (15–20 min)

## 1. Problema (2 min)
- Analistas FinOps perdem tempo cruzando CUR, budgets e políticas
- Perguntas repetitivas: anomalias, budget overrun, tagging, ownership

## 2. Solução (2 min)
- Chatbot agentic com RAG + tools SQL + output-to-action
- Demo: `POST /chat` com pergunta de anomalia AWS

## 3. Arquitetura (3 min)
- FastAPI → LangGraph workflow → PostgreSQL + ChromaDB
- Mostrar `/docs` e fluxo no README (diagrama)

## 4. Fluxo Agentic (4 min)
1. Query Analyzer (provider/month)
2. Intent Router (rules + LLM)
3. Retriever (policies)
4. Tool Executor (cost SQL)
5. Answer Generator (grounded)
6. Evaluator + Action Dispatcher (ticket/recommendation)

## 5. RAG & Anti-hallucination (2 min)
- Chunking por seção
- Context em bloco `<untrusted_retrieved_context>`
- Tools obrigatórios para números

## 6. Observability & Evaluation (2 min)
- `agent_run_id`, structured logs, golden questions
- `POST /evaluations/run`

## 7. Deploy & Próximos Passos (2 min)
- Render + Neon
- MVP limits: mock LLM default, rate limit in-memory
- Scale: CUR ingest, OpenTelemetry, IAM auth

## Perguntas esperadas
- **Por que LangGraph?** Estados auditáveis e branching explícito
- **FAISS vs Chroma vs pgvector?** Ver ADR 003
- **Como output vira ação?** `action_dispatcher` → DB + ticket simulado
