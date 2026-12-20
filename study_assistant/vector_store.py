"""Thin wrapper around a persistent ChromaDB collection."""
from __future__ import annotations

from dataclasses import dataclass

import chromadb

from .chunking import Chunk
from .embeddings import Embedder


@dataclass
class RetrievedChunk:
    source: str
    page: int
    text: str
    distance: float  # cosine distance, lower = more similar

    @property
    def citation(self) -> str:
        return f"{self.source}, p. {self.page}"


class VectorStore:
    def __init__(self, embedder: Embedder, persist_dir: str | None = None, collection: str = "lectures"):
        self.embedder = embedder
        self.client = chromadb.PersistentClient(path=persist_dir) if persist_dir else chromadb.EphemeralClient()
        self.collection_name = collection
        self.collection = self.client.get_or_create_collection(name=collection, metadata={"hnsw:space": "cosine"})

    # ---- writing -------------------------------------------------------
    def add_chunks(self, chunks: list[Chunk], batch_size: int = 64) -> int:
        added = 0
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start:start + batch_size]
            self.collection.upsert(
                ids=[c.id for c in batch],
                documents=[c.text for c in batch],
                metadatas=[c.metadata for c in batch],
                embeddings=self.embedder.embed([c.text for c in batch]),
            )
            added += len(batch)
        return added

    def delete_source(self, source: str) -> None:
        self.collection.delete(where={"source": source})

    def reset(self) -> None:
        self.client.delete_collection(self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name, metadata={"hnsw:space": "cosine"}
        )

    # ---- reading -------------------------------------------------------
    def count(self) -> int:
        return self.collection.count()

    def sources(self) -> list[str]:
        if self.count() == 0:
            return []
        metas = self.collection.get(include=["metadatas"])["metadatas"]
        return sorted({m["source"] for m in metas})

    def get_source_chunks(self, source: str) -> list[RetrievedChunk]:
        res = self.collection.get(where={"source": source}, include=["documents", "metadatas"])
        items = [
            RetrievedChunk(source=m["source"], page=int(m["page"]), text=d, distance=0.0)
            for d, m in zip(res["documents"], res["metadatas"])
        ]
        return sorted(items, key=lambda c: c.page)

    def search(self, query: str, k: int = 4, source: str | None = None) -> list[RetrievedChunk]:
        if self.count() == 0:
            return []
        res = self.collection.query(
            query_embeddings=self.embedder.embed([query]),
            n_results=min(k, self.count()),
            where={"source": source} if source else None,
            include=["documents", "metadatas", "distances"],
        )
        return [
            RetrievedChunk(source=m["source"], page=int(m["page"]), text=d, distance=float(dist))
            for d, m, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
        ]
