
import hashlib
import json
from datetime import datetime, timezone


class Block:
    def __init__(
        self,
        index,
        transactions,
        previous_hash,
        timestamp=None
    ):
        self.index = int(index)

        self.timestamp = timestamp or (
            datetime.now(timezone.utc)
            .replace(tzinfo=None, microsecond=0)
            .isoformat()
        )

        self.transactions = [
            transaction.to_dict()
            if hasattr(transaction, "to_dict")
            else transaction
            for transaction in transactions
        ]

        self.previous_hash = str(previous_hash)

        self.merkle_root = self.calculate_merkle_root()
        self.block_hash = self.calculate_hash()

    def calculate_merkle_root(self):
        if not self.transactions:
            return hashlib.sha256(b"").hexdigest()

        transaction_hashes = [
            transaction["transaction_hash"]
            for transaction in self.transactions
        ]

        while len(transaction_hashes) > 1:
            if len(transaction_hashes) % 2 != 0:
                transaction_hashes.append(transaction_hashes[-1])

            next_level = []

            for i in range(0, len(transaction_hashes), 2):
                combined = (
                    transaction_hashes[i] +
                    transaction_hashes[i + 1]
                )

                next_level.append(
                    hashlib.sha256(
                        combined.encode("utf-8")
                    ).hexdigest()
                )

            transaction_hashes = next_level

        return transaction_hashes[0]

    def calculate_hash(self):
        block_data = {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "merkle_root": self.merkle_root
        }

        serialized_data = json.dumps(
            block_data,
            sort_keys=True,
            separators=(",", ":")
        )

        return hashlib.sha256(
            serialized_data.encode("utf-8")
        ).hexdigest()

    def to_dict(self):
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "merkle_root": self.merkle_root,
            "block_hash": self.block_hash
        }
