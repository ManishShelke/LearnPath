-- Optional PostgreSQL + pgvector acceleration script for production deployments.
-- Run after Alembic creates tables on PostgreSQL:
--   psql "$DATABASE_URL" -f migrations/pgvector_setup.sql

CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE document_chunks
    ADD COLUMN IF NOT EXISTS embedding_vector vector(384);

CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding_hnsw
    ON document_chunks
    USING hnsw (embedding_vector vector_cosine_ops);
