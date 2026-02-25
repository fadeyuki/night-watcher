"""Document store for large artifacts in Night-Watcher memory layer."""

import json
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Any

from config.logging_config import get_logger


class DocumentStore:
    """File-based document store for large artifacts.

    Stores conversation logs, stack traces, and other large text data.
    """

    def __init__(self, base_directory: str = "./data/documents"):
        """Initialize the document store.

        Args:
            base_directory: Base directory for document storage
        """
        self.base_directory = Path(base_directory)
        self.base_directory.mkdir(parents=True, exist_ok=True)

        # Subdirectories by type
        self.subdirs = {
            "conversations": self.base_directory / "conversations",
            "incidents": self.base_directory / "incidents",
            "debug_logs": self.base_directory / "debug_logs",
            "retrospectives": self.base_directory / "retrospectives",
        }

        for subdir in self.subdirs.values():
            subdir.mkdir(parents=True, exist_ok=True)

        self.logger = get_logger("DocumentStore")

    def _get_path(self, doc_type: str, doc_id: str) -> Path:
        """Get the file path for a document."""
        if doc_type not in self.subdirs:
            raise ValueError(f"Unknown document type: {doc_type}")
        return self.subdirs[doc_type] / f"{doc_id}.json"

    async def store(
        self,
        doc_type: str,
        doc_id: str,
        content: str | dict[str, Any],
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Store a document.

        Args:
            doc_type: Document type (conversations, incidents, debug_logs, retrospectives)
            doc_id: Document ID
            content: Document content (string or dict)
            metadata: Optional metadata

        Returns:
            Document ID
        """
        path = self._get_path(doc_type, doc_id)

        document = {
            "id": doc_id,
            "type": doc_type,
            "content": content,
            "metadata": metadata or {},
            "created_at": datetime.utcnow().isoformat(),
        }

        # Write asynchronously
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: path.write_text(json.dumps(document, indent=2), encoding="utf-8"),
        )

        self.logger.debug("Stored document", doc_type=doc_type, doc_id=doc_id)
        return doc_id

    async def retrieve(self, doc_type: str, doc_id: str) -> dict[str, Any] | None:
        """Retrieve a document.

        Args:
            doc_type: Document type
            doc_id: Document ID

        Returns:
            Document data or None if not found
        """
        path = self._get_path(doc_type, doc_id)

        loop = asyncio.get_event_loop()
        try:
            content = await loop.run_in_executor(
                None, lambda: path.read_text(encoding="utf-8")
            )
            return json.loads(content)
        except FileNotFoundError:
            return None
        except json.JSONDecodeError as e:
            self.logger.warning("Invalid document JSON", path=str(path), error=str(e))
            return None

    async def delete(self, doc_type: str, doc_id: str) -> bool:
        """Delete a document.

        Args:
            doc_type: Document type
            doc_id: Document ID

        Returns:
            True if deleted, False if not found
        """
        path = self._get_path(doc_type, doc_id)

        loop = asyncio.get_event_loop()
        try:
            await loop.run_in_executor(None, lambda: path.unlink())
            self.logger.debug("Deleted document", doc_type=doc_type, doc_id=doc_id)
            return True
        except FileNotFoundError:
            return False

    async def list_documents(
        self, doc_type: str, limit: int = 100
    ) -> list[dict[str, Any]]:
        """List documents of a type.

        Args:
            doc_type: Document type
            limit: Maximum number to return

        Returns:
            List of document metadata (id, type, created_at)
        """
        if doc_type not in self.subdirs:
            return []

        directory = self.subdirs[doc_type]
        loop = asyncio.get_event_loop()

        def _list() -> list[dict[str, Any]]:
            files = list(directory.glob("*.json"))[:limit]
            documents = []
            for f in files:
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                    documents.append({
                        "id": data.get("id", f.stem),
                        "type": data.get("type", doc_type),
                        "created_at": data.get("created_at"),
                    })
                except (json.JSONDecodeError, FileNotFoundError):
                    continue
            return documents

        return await loop.run_in_executor(None, _list)

    async def store_conversation(
        self,
        conversation_id: str,
        messages: list[dict[str, Any]],
        context: dict[str, Any] | None = None,
    ) -> str:
        """Store a conversation log.

        Args:
            conversation_id: Conversation ID
            messages: List of message dictionaries
            context: Optional conversation context

        Returns:
            Conversation ID
        """
        return await self.store(
            doc_type="conversations",
            doc_id=conversation_id,
            content={"messages": messages, "context": context or {}},
            metadata={"message_count": len(messages)},
        )

    async def store_incident_log(
        self,
        incident_id: str,
        alert_data: dict[str, Any],
        debug_log: str | None = None,
        resolution: dict[str, Any] | None = None,
    ) -> str:
        """Store an incident log.

        Args:
            incident_id: Incident ID
            alert_data: Original alert data
            debug_log: Optional debug session log
            resolution: Optional resolution data

        Returns:
            Incident ID
        """
        return await self.store(
            doc_type="incidents",
            doc_id=incident_id,
            content={
                "alert": alert_data,
                "debug_log": debug_log,
                "resolution": resolution,
            },
            metadata={"status": resolution.get("status") if resolution else "open"},
        )

    async def store_debug_log(
        self,
        session_id: str,
        log: str,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Store a debug session log.

        Args:
            session_id: Debug session ID
            log: Debug log content
            metadata: Optional metadata

        Returns:
            Session ID
        """
        return await self.store(
            doc_type="debug_logs",
            doc_id=session_id,
            content=log,
            metadata=metadata,
        )

    async def store_retrospective(
        self,
        retro_id: str,
        report: dict[str, Any],
    ) -> str:
        """Store a retrospective report.

        Args:
            retro_id: Retrospective ID
            report: Report data

        Returns:
            Retrospective ID
        """
        return await self.store(
            doc_type="retrospectives",
            doc_id=retro_id,
            content=report,
            metadata={"period": report.get("period")},
        )
