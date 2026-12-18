
import hashlib
import json
from datetime import datetime, timezone


class Transaction:
    ALLOWED_TYPES = {
        "CERTIFICATE_ISSUED",
        "CERTIFICATE_REVOKED"
    }

    def __init__(
        self,
        certificate_id,
        certificate_hash,
        transaction_type="CERTIFICATE_ISSUED"
    ):
        self.certificate_id = int(certificate_id)
        self.certificate_hash = str(certificate_hash)
        self.transaction_type = str(transaction_type).upper()

        if self.transaction_type not in self.ALLOWED_TYPES:
            raise ValueError("Invalid certificate transaction type.")

        # UTC timestamp without timezone suffix, compatible with MySQL DATETIME.
        self.timestamp = (
            datetime.now(timezone.utc)
            .replace(tzinfo=None, microsecond=0)
            .isoformat()
        )

        self.transaction_hash = self.calculate_hash()

    def to_dict(self):
        return {
            "certificate_id": self.certificate_id,
            "certificate_hash": self.certificate_hash,
            "transaction_type": self.transaction_type,
            "timestamp": self.timestamp,
            "transaction_hash": self.transaction_hash
        }

    def calculate_hash(self):
        transaction_data = {
            "certificate_id": self.certificate_id,
            "certificate_hash": self.certificate_hash,
            "transaction_type": self.transaction_type,
            "timestamp": self.timestamp
        }

        serialized_data = json.dumps(
            transaction_data,
            sort_keys=True,
            separators=(",", ":")
        )

        return hashlib.sha256(
            serialized_data.encode("utf-8")
        ).hexdigest()
