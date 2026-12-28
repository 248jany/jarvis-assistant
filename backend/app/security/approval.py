import hashlib
import hmac
import json
import threading
import uuid

from datetime import datetime, timedelta, timezone
from pathlib import Path


class ApprovalManager:

    APPROVAL_TIMEOUT_MINUTES = 15

    def __init__(
        self,
        storage_file="approval.json",
        secret_file="approval_secret.key"
    ):

        self.storage_file = Path(storage_file)
        self.secret_file = Path(secret_file)

        # Thread-safety lock.
        #
        # RLock is required because public methods such as
        # consume() call helper methods such as
        # _get_valid_request(), which may themselves acquire
        # the same lock.
        self._lock = threading.RLock()

        # Make sure the parent directories exist
        self.storage_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.secret_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._secret = self._load_or_create_secret()

        self.requests = self._load_requests()

    # =========================================================
    # CREATE APPROVAL REQUEST
    # =========================================================

    def create_request(
        self,
        tool_name: str,
        risk_level: str,
        reason: str,
        parameters: dict | None = None,
        requester_id: str | None = None
    ):

        with self._lock:

            approval_id = str(uuid.uuid4())

            request = {
                "approval_id": approval_id,
                "tool": tool_name,
                "risk_level": risk_level,
                "reason": reason,
                "parameters": parameters or {},
                "requester_id": requester_id,
                "status": "PENDING",
                "created_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            request["integrity_signature"] = (
                self._calculate_signature(request)
            )

            self.requests[approval_id] = request

            self._save_requests()

            return request

    # =========================================================
    # APPROVE
    # =========================================================

    def approve(self, approval_id: str):

        with self._lock:

            request = self._get_valid_request(
                approval_id
            )

            if not request:
                return {
                    "success": False,
                    "status": "NOT_FOUND",
                    "approval_id": approval_id
                }

            if request["status"] != "PENDING":
                return {
                    "success": False,
                    "status": "INVALID_STATE",
                    "approval_id": approval_id,
                    "current_status": request["status"]
                }

            request["status"] = "APPROVED"
            request["approved_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            request["integrity_signature"] = (
                self._calculate_signature(request)
            )

            self._save_requests()

            return request

    # =========================================================
    # REJECT
    # =========================================================

    def reject(self, approval_id: str):

        with self._lock:

            request = self._get_valid_request(
                approval_id
            )

            if not request:
                return {
                    "success": False,
                    "status": "NOT_FOUND",
                    "approval_id": approval_id
                }

            if request["status"] != "PENDING":
                return {
                    "success": False,
                    "status": "INVALID_STATE",
                    "approval_id": approval_id,
                    "current_status": request["status"]
                }

            request["status"] = "REJECTED"
            request["rejected_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            request["integrity_signature"] = (
                self._calculate_signature(request)
            )

            self._save_requests()

            return request

    # =========================================================
    # GET REQUEST
    # =========================================================

    def get_request(self, approval_id: str):

        with self._lock:

            return self._get_valid_request(
                approval_id
            )

    # =========================================================
    # CONSUME APPROVAL
    # =========================================================

    def consume(self, approval_id: str):

        with self._lock:

            request = self._get_valid_request(
                approval_id
            )

            if not request:
                return {
                    "success": False,
                    "status": "NOT_FOUND",
                    "approval_id": approval_id
                }

            if request["status"] != "APPROVED":
                return {
                    "success": False,
                    "status": "INVALID_STATE",
                    "approval_id": approval_id,
                    "current_status": request["status"]
                }

            request["status"] = "CONSUMED"
            request["consumed_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            request["integrity_signature"] = (
                self._calculate_signature(request)
            )

            self._save_requests()

            return {
                "success": True,
                "status": "CONSUMED",
                "approval_id": approval_id,
                "request": request
            }

    # =========================================================
    # EXPIRATION
    # =========================================================

    def check_expiration(self, approval_id: str):

        with self._lock:

            request = self._get_valid_request(
                approval_id
            )

            if not request:
                return {
                    "success": False,
                    "status": "NOT_FOUND",
                    "approval_id": approval_id
                }

            if request["status"] != "APPROVED":
                return {
                    "success": True,
                    "status": request["status"],
                    "approval_id": approval_id
                }

            try:

                approved_at = datetime.fromisoformat(
                    request["approved_at"]
                )

                # Normalize legacy naive timestamps to UTC.
                if approved_at.tzinfo is None:
                    approved_at = approved_at.replace(
                        tzinfo=timezone.utc
                    )
                else:
                    approved_at = approved_at.astimezone(
                        timezone.utc
                    )

            except (
                KeyError,
                ValueError,
                TypeError
            ):

                request["status"] = "EXPIRED"
                request["expired_at"] = datetime.now(
                    timezone.utc
                ).isoformat()

                request["expiration_reason"] = (
                    "Invalid or missing approval timestamp."
                )

                request["integrity_signature"] = (
                    self._calculate_signature(request)
                )

                self._save_requests()

                return {
                    "success": False,
                    "status": "EXPIRED",
                    "approval_id": approval_id,
                    "reason": (
                        "Invalid or missing approval timestamp."
                    )
                }

            expiration_time = (
                approved_at
                + timedelta(
                    minutes=self.APPROVAL_TIMEOUT_MINUTES
                )
            )

            if datetime.now(
                timezone.utc
            ) >= expiration_time:

                request["status"] = "EXPIRED"
                request["expired_at"] = datetime.now(
                    timezone.utc
                ).isoformat()

                request["expiration_reason"] = (
                    f"Approval exceeded "
                    f"{self.APPROVAL_TIMEOUT_MINUTES}-minute timeout."
                )

                request["integrity_signature"] = (
                    self._calculate_signature(request)
                )

                self._save_requests()

                return {
                    "success": False,
                    "status": "EXPIRED",
                    "approval_id": approval_id,
                    "reason": request[
                        "expiration_reason"
                    ]
                }

            return {
                "success": True,
                "status": "APPROVED",
                "approval_id": approval_id,
                "expires_at": expiration_time.isoformat()
            }

    # =========================================================
    # INTEGRITY VERIFICATION
    # =========================================================

    def verify_integrity(self, approval_id: str):

        with self._lock:

            request = self.requests.get(
                approval_id
            )

            if not request:

                return {
                    "success": False,
                    "status": "NOT_FOUND",
                    "approval_id": approval_id
                }

            # Storage-key integrity
            if request.get(
                "approval_id"
            ) != approval_id:

                return {
                    "success": False,
                    "status": "INTEGRITY_VIOLATION",
                    "approval_id": approval_id,
                    "reason": (
                        "Storage key does not match "
                        "internal approval_id."
                    )
                }

            stored_signature = request.get(
                "integrity_signature"
            )

            if not stored_signature:

                return {
                    "success": False,
                    "status": "INTEGRITY_VIOLATION",
                    "approval_id": approval_id,
                    "reason": (
                        "Approval record has no "
                        "integrity signature."
                    )
                }

            expected_signature = (
                self._calculate_signature(
                    request
                )
            )

            if not hmac.compare_digest(
                stored_signature,
                expected_signature
            ):

                return {
                    "success": False,
                    "status": "INTEGRITY_VIOLATION",
                    "approval_id": approval_id,
                    "reason": (
                        "Approval record integrity "
                        "verification failed."
                    )
                }

            return {
                "success": True,
                "status": "VALID",
                "approval_id": approval_id
            }

    # =========================================================
    # GET VALID REQUEST
    # =========================================================

    def _get_valid_request(self, approval_id: str):

        with self._lock:

            request = self.requests.get(
                approval_id
            )

            if not request:
                return None

            if request.get(
                "approval_id"
            ) != approval_id:
                return None

            integrity = self.verify_integrity(
                approval_id
            )

            if not integrity["success"]:
                return None

            return request

    # =========================================================
    # SIGNATURE CALCULATION
    # =========================================================

    def _calculate_signature(self, request: dict):

        signed_data = {
            key: value
            for key, value in request.items()
            if key != "integrity_signature"
        }

        canonical_data = json.dumps(
            signed_data,
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")

        return hmac.new(
            self._secret,
            canonical_data,
            hashlib.sha256
        ).hexdigest()

    # =========================================================
    # SECRET MANAGEMENT
    # =========================================================

    def _load_or_create_secret(self):
        """
        Load the existing approval integrity secret.

        Fail closed if the secret is missing, unreadable,
        empty, or invalid.
        """

        if not self.secret_file.exists():
            raise RuntimeError(
                "Approval integrity secret is missing."
            )

        try:
            secret = self.secret_file.read_bytes()

        except OSError as exc:
            raise RuntimeError(
                "Unable to read approval integrity secret."
            ) from exc

        if len(secret) < 32:
            raise RuntimeError(
                "Approval integrity secret is invalid."
            )

        return secret

    # =========================================================
    # LOAD APPROVAL REQUESTS
    # =========================================================

    def _load_requests(self):

        with self._lock:

            if not self.storage_file.exists():
                return {}

            try:

                content = self.storage_file.read_text(
                    encoding="utf-8"
                )

                if not content.strip():
                    return {}

                data = json.loads(content)

                if not isinstance(data, dict):
                    return {}

                return data

            except json.JSONDecodeError:

                backup_file = (
                    self.storage_file.with_suffix(
                        ".corrupted.json"
                    )
                )

                try:

                    self.storage_file.replace(
                        backup_file
                    )

                except OSError:
                    pass

                return {}

            except OSError:

                return {}

    # =========================================================
    # SAVE APPROVAL REQUESTS
    # =========================================================

    def _save_requests(self):

        with self._lock:

            temporary_file = (
                self.storage_file.with_suffix(
                    ".tmp"
                )
            )

            temporary_file.write_text(
                json.dumps(
                    self.requests,
                    indent=4
                ),
                encoding="utf-8"
            )

            temporary_file.replace(
                self.storage_file
            )