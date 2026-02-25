"""Vector store interface for Night-Watcher memory layer."""

import asyncio
from typing import Any
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from config.logging_config import get_logger


class VectorStoreError(Exception):
    """Exception for vector store errors."""

    pass


class VectorStore:
    """Vector store for semantic search using ChromaDB.

    Provides embeddings-based search for documents, code, and conversations.
    """

    def __init__(self, persist_directory: str = "./data/vectors"):
        """Initialize the vector store.

        Args:
            persist_directory: Directory to persist vector data
        """
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        self._client: chromadb.ClientAPI | None = None
        self._collections: dict[str, chromadb.Collection] = {}

        self.logger = get_logger("VectorStore")

    @property
    def client(self) -> chromadb.ClientAPI:
        """Get or create ChromaDB client."""
        if self._client is None:
            self._client = chromadb.PersistentClient(
                path=str(self.persist_directory),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        return self._client

    def get_collection(self, name: str) -> chromadb.Collection:
        """Get or create a collection.

        Args:
            name: Collection name

        Returns:
            ChromaDB collection
        """
        if name not in self._collections:
            self._collections[name] = self.client.get_or_create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"},  # Cosine similarity
            )
        return self._collections[name]

    async def add(
        self,
        collection: str,
        documents: list[str],
        metadatas: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
    ) -> list[str]:
        """Add documents to a collection.

        Args:
            collection: Collection name
            documents: List of document texts
            metadatas: Optional metadata for each document
            ids: Optional IDs for each document (auto-generated if not provided)

        Returns:
            List of document IDs
        """
        col = self.get_collection(collection)

        # Generate IDs if not provided
        if ids is None:
            import uuid
            ids = [f"doc_{uuid.uuid4().hex[:12]}" for _ in documents]

        # Run in executor to avoid blocking
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: col.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids,
            )
        )

        self.logger.debug("Added documents", collection=collection, count=len(documents))
        return ids

    async def search(
        self,
        collection: str,
        query: str,
        n_results: int = 5,
        filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Search for similar documents.

        Args:
            collection: Collection name
            query: Search query
            n_results: Number of results to return
            filter: Optional metadata filter

        Returns:
            List of results with document, metadata, and distance
        """
        col = self.get_collection(collection)

        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            lambda: col.query(
                query_texts=[query],
                n_results=n_results,
                where=filter,
                include=["documents", "metadatas", "distances"],
            )
        )

        # Format results
        formatted = []
        if results["documents"] and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                formatted.append({
                    "document": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0,
                })

        return formatted

    async def delete(self, collection: str, ids: list[str]) -> None:
        """Delete documents from a collection.

        Args:
            collection: Collection name
            ids: Document IDs to delete
        """
        col = self.get_collection(collection)
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: col.delete(ids=ids))
        self.logger.debug("Deleted documents", collection=collection, count=len(ids))

    async def count(self, collection: str) -> int:
        """Get document count in a collection.

        Args:
            collection: Collection name

        Returns:
            Number of documents
        """
        col = self.get_collection(collection)
        return col.count()

    async def list_collections(self) -> list[str]:
        """List all collections.

        Returns:
            List of collection names
        """
        return [col.name for col in self.client.list_collections()]
