# ADR 003: ChromaDB for Vector Search (MVP)

## Status
Accepted

## Context
RAG requires embeddings, metadata filtering, and local/dev simplicity.

## Decision
Use ChromaDB with persistent directory; sync chunks from PostgreSQL `rag_chunks`.

## Alternatives Considered
| Option | Pros | Cons |
|--------|------|------|
| FAISS | Fast, simple | No native metadata filter API; manual persistence |
| pgvector | Single datastore, ACID | Heavier ops; embedding ops in DB |
| ChromaDB | Metadata filters, persistence | Extra component |

## Consequences
- Good MVP velocity and metadata filtering
- Production path: evaluate pgvector or managed vector DB when scale demands
