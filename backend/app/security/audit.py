import hashlib
import hmac
import json
import threading

from datetime import datetime, timezone
from pathlib import Path


class AuditLogger:
    def __init__(
        self,
        log_file="audit.json",
        secret_file="audit_secret.key"
    ):
        self.log_file = Path(log_file)
        self.secret_file = Path(secret_file)

        # Thread-safety lock.
        # RLock is used because log() calls _load_logs().
        self._lock = threading.RLock()

        self.log_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.secret_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._secret = self._load_secret()

        if not self.log_file.exists():
            self.log_file.write_text(
                "[]",
                encoding="utf-8"
            )

    # =========================================================
    # SECRET MANAGEMENT
    # =========================================================

    def _load_secret(self):
        """
        Load the existing audit integrity secret.

        Fail closed if the secret is missing, unreadable,
        empty, or invalid.
        """

        if not self.secret_file.exists():
            raise RuntimeError(
                "Audit integrity secret is missing."
            )

        try:
            secret = self.secret_file.read_bytes()

        except OSError as exc:
            raise RuntimeError(
                "Unable to read audit integrity secret."
            ) from exc

        if len(secret) < 32:
            raise RuntimeError(
                "Audit integrity secret is invalid."
            )

        return secret

    # =========================================================
    # CANONICAL EVENT REPRESENTATION
    # =========================================================

    def _canonical_event(self, event):
        """
        Return the exact fields covered by the HMAC.

        The previous event signature is included so that
        every event is cryptographically linked to the
        event before it.
        """

        return {
            "timestamp": event["timestamp"],
            "event_type": event["event_type"],
            "details": event["details"],
            "previous_signature": event[
                "previous_signature"
            ],
        }

    # =========================================================
    # EVENT SIGNATURE
    # =========================================================

    def _sign_event(self, event):
        """
        Create an HMAC-SHA256 signature for an audit event.
        """

        canonical = json.dumps(
            self._canonical_event(event),
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")

        return hmac.new(
            self._secret,
            canonical,
            hashlib.sha256
        ).hexdigest()

    # =========================================================
    # EVENT VERIFICATION
    # =========================================================

    def _verify_event(self, event):
        """
        Verify the integrity of one audit event.

        Returns:
            True  -> valid
            False -> invalid
        """

        if not isinstance(event, dict):
            return False

        required_fields = {
            "timestamp",
            "event_type",
            "details",
            "previous_signature",
            "integrity_signature",
        }

        if not required_fields.issubset(
            event.keys()
        ):
            return False

        stored_signature = event.get(
            "integrity_signature"
        )

        if not isinstance(
            stored_signature,
            str
        ):
            return False

        previous_signature = event.get(
            "previous_signature"
        )

        if not isinstance(
            previous_signature,
            str
        ):
            return False

        try:
            expected_signature = (
                self._sign_event(event)
            )

        except (
            KeyError,
            TypeError,
            ValueError
        ):
            return False

        return hmac.compare_digest(
            stored_signature,
            expected_signature
        )

    # =========================================================
    # LOG EVENT
    # =========================================================

    def log(
        self,
        event_type: str,
        details: dict
    ):
        """
        Write one audit event atomically with respect to
        other threads.

        The complete sequence is protected:

            read existing logs
                ↓
            determine previous signature
                ↓
            create event
                ↓
            sign event
                ↓
            append event
                ↓
            write file
        """

        try:

            with self._lock:

                logs = self._load_logs()

                if logs:
                    previous_signature = logs[-1][
                        "integrity_signature"
                    ]
                else:
                    previous_signature = "GENESIS"

                event = {
                    "timestamp": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "event_type": event_type,
                    "details": details,
                    "previous_signature": (
                        previous_signature
                    ),
                }

                event["integrity_signature"] = (
                    self._sign_event(event)
                )

                logs.append(event)

                self.log_file.write_text(
                    json.dumps(
                        logs,
                        indent=4
                    ),
                    encoding="utf-8"
                )

                return event

        except Exception as error:

            # Audit logging itself must never crash JARVIS.
            print(
                f"[AUDIT ERROR] Unable to write audit event: {error}"
            )

            return None

    # =========================================================
    # LOAD AUDIT LOGS
    # =========================================================

    def _load_logs(self):

        with self._lock:

            try:
                content = self.log_file.read_text(
                    encoding="utf-8"
                )

                logs = json.loads(content)

            except json.JSONDecodeError:

                backup_file = self.log_file.with_suffix(
                    ".corrupted.json"
                )

                try:
                    self.log_file.replace(
                        backup_file
                    )
                except OSError:
                    pass

                logs = []

                recovery_event = {
                    "timestamp": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "event_type": "AUDIT_LOG_RECOVERY",
                    "details": {
                        "status": "RECOVERED",
                        "reason": (
                            "Audit log contained invalid JSON."
                        ),
                        "corrupted_file": str(
                            backup_file
                        )
                    },
                    "previous_signature": "GENESIS",
                }

                recovery_event[
                    "integrity_signature"
                ] = self._sign_event(
                    recovery_event
                )

                logs.append(
                    recovery_event
                )

                return logs

            except FileNotFoundError:

                return []

            # -------------------------------------------------
            # Validate overall log structure
            # -------------------------------------------------

            if not isinstance(logs, list):
                raise RuntimeError(
                    "Audit log format is invalid."
                )

            # -------------------------------------------------
            # Verify cryptographic chain
            # -------------------------------------------------

            previous_signature = "GENESIS"

            for event in logs:

                if not self._verify_event(event):
                    raise RuntimeError(
                        "Audit log integrity verification failed."
                    )

                if event[
                    "previous_signature"
                ] != previous_signature:
                    raise RuntimeError(
                        "Audit log chain integrity verification failed."
                    )

                previous_signature = event[
                    "integrity_signature"
                ]

            return logs