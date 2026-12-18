
import hashlib
import json


def calculate_transaction_hash(transaction):
    transaction_data = {
        "certificate_id": int(transaction["certificate_id"]),
        "certificate_hash": str(transaction["certificate_hash"]),
        "transaction_type": str(transaction["transaction_type"]),
        "timestamp": str(transaction["timestamp"])
    }

    serialized_data = json.dumps(
        transaction_data,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()


def validate_transaction(transaction):
    required_fields = [
        "certificate_id",
        "certificate_hash",
        "transaction_type",
        "timestamp",
        "transaction_hash"
    ]

    if not all(field in transaction for field in required_fields):
        return False

    if transaction["transaction_type"] not in (
        "CERTIFICATE_ISSUED",
        "CERTIFICATE_REVOKED"
    ):
        return False

    return (
        calculate_transaction_hash(transaction)
        == transaction["transaction_hash"]
    )


def validate_block(block):
    for transaction in block.transactions:
        if not validate_transaction(transaction):
            return False

    if block.calculate_merkle_root() != block.merkle_root:
        return False

    if block.calculate_hash() != block.block_hash:
        return False

    return True


def validate_chain(blocks):
    if not blocks:
        return False

    if blocks[0].index != 0:
        return False

    if blocks[0].previous_hash != "0" * 64:
        return False

    for index, block in enumerate(blocks):
        if block.index != index:
            return False

        if not validate_block(block):
            return False

        if index > 0:
            if block.previous_hash != blocks[index - 1].block_hash:
                return False

    return True
