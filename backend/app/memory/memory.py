from pathlib import Path
from datetime import datetime, timezone
import hashlib
import hmac
import json


class MemoryStore:
    """
    Secure local memory store.

    Security properties:
    - Requester isolation
    - HMAC integrity protection
    - Fail-closed loading
    - Defensive copies
    - No executable data stored in memory
    """

    def __init__(
        self,
        file_path="memory.json",
        secret_file="memory_secret.key"
    ):
        self.file_path = Path(file_path)
        self.secret_file = Path(secret_file)

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.secret_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._secret = self._load_or_create_secret()

        self.memories = self._load()

    # =========================================================
    # SECRET MANAGEMENT
    # =========================================================

    def _load_or_create_secret(self):
        """
        Load the existing memory integrity secret.

        Fail closed if the secret is missing, unreadable,
        empty, or invalid.
        """

        if not self.secret_file.exists():
            raise RuntimeError(
                "Memory integrity secret is missing."
            )

        try:
            secret = self.secret_file.read_bytes()

        except OSError as exc:
            raise RuntimeError(
                "Unable to read memory integrity secret."
            ) from exc

        if len(secret) < 32:
            raise RuntimeError(
                "Memory integrity secret is invalid."
            )

        return secret

    # =========================================================
    # CANONICAL MEMORY REPRESENTATION
    # =========================================================

    def _canonical_data(self, memory):
        """
        Return the exact fields covered by the HMAC signature.
        """

        return {
            "content": memory["content"],
            "type": memory["type"],
            "requester_id": memory["requester_id"],
            "created_at": memory["created_at"],
        }

    # =========================================================
    # CREATE MEMORY SIGNATURE
    # =========================================================

    def _sign_memory(self, memory):
        """
        Create HMAC-SHA256 signature for a memory record.
        """

        canonical = json.dumps(
            self._canonical_data(memory),
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")

        return hmac.new(
            self._secret,
            canonical,
            hashlib.sha256
        ).hexdigest()

    # =========================================================
    # VERIFY MEMORY SIGNATURE
    # =========================================================

    def _verify_memory(self, memory):
        """
        Verify memory integrity.

        Returns:
            True  -> valid
            False -> invalid
        """

        if not isinstance(memory, dict):
            return False

        required_fields = {
            "content",
            "type",
            "requester_id",
            "created_at",
            "integrity_signature",
        }

        if not required_fields.issubset(memory.keys()):
            return False

        stored_signature = memory.get(
            "integrity_signature"
        )

        if not isinstance(stored_signature, str):
            return False

        expected_signature = self._sign_memory(
            memory
        )

        return hmac.compare_digest(
            stored_signature,
            expected_signature
        )

    # =========================================================
    # LOAD MEMORY
    # =========================================================

    def _load(self):
        """
        Load memory from disk.

        Security rule:
        If any stored memory has invalid integrity,
        fail closed instead of accepting tampered data.
        """

        if not self.file_path.exists():
            return []

        try:
            with open(
                self.file_path,
                "r",
                encoding="utf-8"
            ) as file:
                data = json.load(file)

        except (json.JSONDecodeError, OSError) as exc:
            raise RuntimeError(
                "Memory storage could not be loaded safely."
            ) from exc

        if not isinstance(data, list):
            raise RuntimeError(
                "Memory storage format is invalid."
            )

        for memory in data:
            if not self._verify_memory(memory):
                raise RuntimeError(
                    "Memory integrity verification failed."
                )

        return data

    # =========================================================
    # SAVE MEMORY
    # =========================================================

    def _save(self):
        """
        Persist memory to disk.
        """

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            self.file_path,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                self.memories,
                file,
                indent=4
            )

    # =========================================================
    # ADD MEMORY
    # =========================================================

    def add(
        self,
        content,
        memory_type="general",
        requester_id=None
    ):
        if not isinstance(content, str):
            raise TypeError(
                "Memory content must be a string."
            )

        if not content.strip():
            raise ValueError(
                "Memory content cannot be empty."
            )

        if not isinstance(memory_type, str):
            raise TypeError(
                "Memory type must be a string."
            )

        if not isinstance(requester_id, str):
            raise TypeError(
                "requester_id must be a string."
            )

        if not requester_id.strip():
            raise ValueError(
                "requester_id cannot be empty."
            )

        memory = {
            "content": content,
            "type": memory_type,
            "requester_id": requester_id,
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        memory["integrity_signature"] = (
            self._sign_memory(memory)
        )

        self.memories.append(memory)

        self._save()

        return memory.copy()

    # =========================================================
    # GET ALL MEMORY
    # =========================================================

    def get_all(self, requester_id=None):
        if not isinstance(requester_id, str):
            raise TypeError(
                "requester_id must be a string."
            )

        if not requester_id.strip():
            raise ValueError(
                "requester_id cannot be empty."
            )

        results = []

        for memory in self.memories:

            if not self._verify_memory(memory):
                raise RuntimeError(
                    "Memory integrity verification failed."
                )

            if memory.get("requester_id") == requester_id:
                results.append(
                    memory.copy()
                )

        return results

    # =========================================================
    # SEARCH MEMORY
    # =========================================================

    def search(self, query, requester_id=None):
        if not isinstance(query, str):
            raise TypeError(
                "Query must be a string."
            )

        if not query.strip():
            raise ValueError(
                "Query cannot be empty."
            )

        if not isinstance(requester_id, str):
            raise TypeError(
                "requester_id must be a string."
            )

        if not requester_id.strip():
            raise ValueError(
                "requester_id cannot be empty."
            )

        query_words = query.lower().split()

        results = []

        for memory in self.memories:

            # -------------------------------------------------
            # VERIFY INTEGRITY BEFORE USING MEMORY
            # -------------------------------------------------

            if not self._verify_memory(memory):
                raise RuntimeError(
                    "Memory integrity verification failed."
                )

            # -------------------------------------------------
            # REQUESTER ISOLATION
            # -------------------------------------------------

            if memory.get("requester_id") != requester_id:
                continue

            content = memory.get(
                "content",
                ""
            ).lower()

            score = sum(
                1
                for word in query_words
                if word in content
            )

            if score > 0:
                results.append(
                    {
                        "memory": memory.copy(),
                        "score": score,
                    }
                )

        results.sort(
            key=lambda result: result["score"],
            reverse=True
        )

        return results