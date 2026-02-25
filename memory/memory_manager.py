"""Unified memory manager for Night-Watcher."""

from typing import Any
from datetime import datetime

from memory.vector_store import VectorStore
from memory.structured_store import StructuredStore
from memory.document_store import DocumentStore

from config.logging_config import get_logger


class MemoryManager:
    """Unified interface for all memory storage backends.

    Provides a high-level API for storing and retrieving:
    - Incidents and their resolutions
    - Conversations with users
    - Known solutions and patterns
    - Codebase index
    - Documents and artifacts
    """

    def __init__(
        self,
        vector_db_path: str = "./data/vectors",
        database_url: str = "sqlite+aiosqlite:///./data/night-watcher.db",
        document_db_path: str = "./data/documents",
    ):
        """Initialize the memory manager.

        Args:
            vector_db_path: Path for vector database
            database_url: URL for structured database
            document_db_path: Path for document storage
        """
        self.vector = VectorStore(persist_directory=vector_db_path)
        self.structured = StructuredStore(database_url=database_url)
        self.documents = DocumentStore(base_directory=document_db_path)

        self.logger = get_logger("MemoryManager")

    async def initialize(self) -> None:
        """Initialize all storage backends."""
        await self.structured.init_db()
        self.logger.info("Memory manager initialized")

    async def close(self) -> None:
        """Close all storage connections."""
        await self.structured.close()

    # === Incident Management ===

    async def store_incident(
        self,
        incident_id: str,
        event_id: str,
        service: str,
        alert_name: str,
        severity: str,
        conversation_id: str | None = None,
    ) -> str:
        """Store a new incident.

        Args:
            incident_id: Unique incident ID
            event_id: Original event ID
            service: Affected service
            alert_name: Alert rule name
            severity: Severity level
            conversation_id: Optional associated conversation ID

        Returns:
            Incident ID
        """
        # Store in structured DB
        await self.structured.add_incident({
            "id": incident_id,
            "event_id": event_id,
            "service": service,
            "alert_name": alert_name,
            "severity": severity,
            "status": "open",
            "conversation_id": conversation_id,
            "metadata_json": {},
        })

        # Also store in vector DB for semantic search
        await self.vector.add(
            collection="incidents",
            documents=[f"{service} {alert_name} {severity}"],
            metadatas=[{
                "incident_id": incident_id,
                "service": service,
                "alert_name": alert_name,
                "severity": severity,
            }],
            ids=[incident_id],
        )

        self.logger.info("Stored incident", incident_id=incident_id)
        return incident_id

    async def get_incident(self, incident_id: str) -> dict[str, Any] | None:
        """Get incident details."""
        return await self.structured.get_incident(incident_id)

    async def resolve_incident(
        self,
        incident_id: str,
        root_cause: str | None = None,
        fix_plan: str | None = None,
    ) -> None:
        """Mark an incident as resolved.

        Args:
            incident_id: Incident ID
            root_cause: Root cause description
            fix_plan: Fix plan description
        """
        await self.structured.update_incident_status(
            incident_id=incident_id,
            status="resolved",
            resolved_at=datetime.utcnow(),
            root_cause=root_cause,
            fix_plan=fix_plan,
        )

        # Add resolution to vector search
        if root_cause or fix_plan:
            await self.vector.add(
                collection="solutions",
                documents=[f"{root_cause or ''} {fix_plan or ''}"],
                metadatas=[{"incident_id": incident_id}],
                ids=[f"resolution_{incident_id}"],
            )

        self.logger.info("Resolved incident", incident_id=incident_id)

    async def search_similar_incidents(
        self,
        query: str,
        service: str | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Search for similar incidents.

        Args:
            query: Search query
            service: Optional service filter
            limit: Maximum results

        Returns:
            List of similar incidents
        """
        filter_dict = {"service": service} if service else None
        results = await self.vector.search(
            collection="incidents",
            query=query,
            n_results=limit,
            filter=filter_dict,
        )

        # Enrich with full incident data
        incidents = []
        for result in results:
            incident_id = result["metadata"].get("incident_id")
            if incident_id:
                incident = await self.get_incident(incident_id)
                if incident:
                    incident["similarity"] = 1 - result["distance"]  # Convert to similarity
                    incidents.append(incident)

        return incidents

    # === Conversation Management ===

    async def store_conversation(
        self,
        conversation_id: str,
        user_id: str,
        channel_id: str,
        source: str,
        messages: list[dict[str, Any]],
        context: dict[str, Any] | None = None,
    ) -> str:
        """Store a conversation.

        Args:
            conversation_id: Conversation ID
            user_id: User ID
            channel_id: Channel ID
            source: Source platform
            messages: List of messages
            context: Optional context

        Returns:
            Conversation ID
        """
        # Store in structured DB
        await self.structured.add_conversation({
            "id": conversation_id,
            "user_id": user_id,
            "channel_id": channel_id,
            "source": source,
            "messages": {},  # Store full messages in document store
            "context": context or {},
        })

        # Store full conversation in document store
        await self.documents.store_conversation(
            conversation_id=conversation_id,
            messages=messages,
            context=context,
        )

        # Add to vector store for search
        if messages:
            last_message = messages[-1].get("content", "") if messages else ""
            await self.vector.add(
                collection="conversations",
                documents=[last_message],
                metadatas=[{
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "source": source,
                }],
                ids=[conversation_id],
            )

        self.logger.debug("Stored conversation", conversation_id=conversation_id)
        return conversation_id

    async def get_conversation(
        self,
        conversation_id: str,
    ) -> dict[str, Any] | None:
        """Get conversation details including full message history."""
        # Get metadata from structured store
        meta = await self.structured.get_conversation(conversation_id)
        if not meta:
            return None

        # Get full messages from document store
        doc = await self.documents.retrieve("conversations", conversation_id)
        if doc:
            meta["messages"] = doc.get("content", {}).get("messages", [])

        return meta

    # === Solution Management ===

    async def store_solution(
        self,
        solution_id: str,
        problem_pattern: str,
        solution: str,
        code_snippets: list[str] | None = None,
        file_paths: list[str] | None = None,
        tags: list[str] | None = None,
    ) -> str:
        """Store a known solution.

        Args:
            solution_id: Solution ID
            problem_pattern: Problem description/pattern
            solution: Solution description
            code_snippets: Optional code snippets
            file_paths: Optional file paths
            tags: Optional tags

        Returns:
            Solution ID
        """
        # Store in structured DB
        await self.structured.add_solution({
            "id": solution_id,
            "problem_pattern": problem_pattern,
            "solution": solution,
            "code_snippets": code_snippets or [],
            "file_paths": file_paths or [],
            "tags": tags or [],
            "confidence": 1.0,
        })

        # Store in vector DB for semantic search
        await self.vector.add(
            collection="solutions",
            documents=[f"{problem_pattern} {solution}"],
            metadatas=[{
                "solution_id": solution_id,
                "tags": tags or [],
            }],
            ids=[solution_id],
        )

        self.logger.info("Stored solution", solution_id=solution_id)
        return solution_id

    async def search_solutions(
        self,
        query: str,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Search for relevant solutions.

        Args:
            query: Search query
            limit: Maximum results

        Returns:
            List of relevant solutions
        """
        results = await self.vector.search(
            collection="solutions",
            query=query,
            n_results=limit,
        )

        # Enrich with full solution data
        solutions = []
        for result in results:
            solution_id = result["metadata"].get("solution_id")
            if solution_id:
                # Try to get from structured store first
                # (would need to implement get_solution in StructuredStore)
                solutions.append({
                    "id": solution_id,
                    "document": result["document"],
                    "metadata": result["metadata"],
                    "similarity": 1 - result["distance"],
                })

        return solutions

    # === Codebase Index ===

    async def index_file(
        self,
        file_path: str,
        content: str,
        language: str = "unknown",
        symbols: list[str] | None = None,
    ) -> str:
        """Index a codebase file.

        Args:
            file_path: File path
            content: File content
            language: Programming language
            symbols: Extracted symbols (classes, functions)

        Returns:
            Index record ID
        """
        import hashlib

        content_hash = hashlib.sha256(content.encode()).hexdigest()
        record_id = f"code_{hashlib.sha256(file_path.encode()).hexdigest()[:16]}"

        # Store in vector DB
        await self.vector.add(
            collection="codebase",
            documents=[content],
            metadatas=[{
                "file_path": file_path,
                "language": language,
                "symbols": symbols or [],
            }],
            ids=[record_id],
        )

        self.logger.debug("Indexed file", file_path=file_path)
        return record_id

    async def search_codebase(
        self,
        query: str,
        language: str | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Search the codebase index.

        Args:
            query: Search query
            language: Optional language filter
            limit: Maximum results

        Returns:
            List of matching code files
        """
        filter_dict = {"language": language} if language else None
        return await self.vector.search(
            collection="codebase",
            query=query,
            n_results=limit,
            filter=filter_dict,
        )

    # === General Search ===

    async def search_all(
        self,
        query: str,
        collections: list[str] | None = None,
        limit_per_collection: int = 3,
    ) -> dict[str, list[dict[str, Any]]]:
        """Search across all collections.

        Args:
            query: Search query
            collections: Collections to search (default: all)
            limit_per_collection: Results per collection

        Returns:
            Dictionary of collection_name -> results
        """
        collections = collections or ["incidents", "solutions", "conversations", "codebase"]
        results = {}

        for collection in collections:
            try:
                results[collection] = await self.vector.search(
                    collection=collection,
                    query=query,
                    n_results=limit_per_collection,
                )
            except Exception as e:
                self.logger.warning(
                    "Search failed for collection",
                    collection=collection,
                    error=str(e),
                )
                results[collection] = []

        return results
