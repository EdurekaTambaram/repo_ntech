
from datetime import datetime

from django.db import transaction

from certificates.db import fetch_one, fetch_all, execute
from certificates.blockchain.block import Block
from certificates.blockchain.transaction import Transaction
from certificates.blockchain.validator import validate_chain


GENESIS_PREVIOUS_HASH = "0" * 64


def _database_timestamp(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%dT%H:%M:%S")

    return str(value).replace(" ", "T")


def _get_or_create_genesis(created_by=None):
    latest = fetch_one("""
        SELECT block_number, block_hash
        FROM blocks
        ORDER BY block_number DESC
        LIMIT 1
        FOR UPDATE
    """)

    if latest:
        return latest

    genesis = Block(
        index=0,
        transactions=[],
        previous_hash=GENESIS_PREVIOUS_HASH
    )

    result = execute("""
        INSERT INTO blocks (
            block_number,
            previous_hash,
            block_hash,
            merkle_root,
            created_by,
            created_at
        )
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        0,
        genesis.previous_hash,
        genesis.block_hash,
        genesis.merkle_root,
        created_by,
        genesis.timestamp.replace("T", " ")
    ))

    return {
        "block_number": 0,
        "block_hash": genesis.block_hash
    }


def record_certificate_transaction(
    certificate_id,
    certificate_hash,
    transaction_type="CERTIFICATE_ISSUED",
    created_by=None
):
    if transaction_type not in (
        "CERTIFICATE_ISSUED",
        "CERTIFICATE_REVOKED"
    ):
        raise ValueError("Invalid transaction type.")

    if len(str(certificate_hash)) != 64:
        raise ValueError("Certificate hash must contain 64 characters.")

    with transaction.atomic():

        latest = _get_or_create_genesis(created_by)

        new_transaction = Transaction(
            certificate_id=certificate_id,
            certificate_hash=certificate_hash,
            transaction_type=transaction_type
        )

        new_block = Block(
            index=int(latest["block_number"]) + 1,
            transactions=[new_transaction],
            previous_hash=latest["block_hash"]
        )

        block_result = execute("""
            INSERT INTO blocks (
                block_number,
                previous_hash,
                block_hash,
                merkle_root,
                created_by,
                created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            new_block.index,
            new_block.previous_hash,
            new_block.block_hash,
            new_block.merkle_root,
            created_by,
            new_block.timestamp.replace("T", " ")
        ))

        block_id = block_result["last_insert_id"]

        transaction_result = execute("""
            INSERT INTO blockchain_records (
                certificate_id,
                transaction_type,
                certificate_hash,
                block_id,
                transaction_hash,
                transaction_status,
                recorded_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            certificate_id,
            transaction_type,
            certificate_hash,
            block_id,
            new_transaction.transaction_hash,
            "CONFIRMED",
            new_transaction.timestamp.replace("T", " ")
        ))

        return {
            "block_id": block_id,
            "block_number": new_block.index,
            "block_hash": new_block.block_hash,
            "transaction_id": transaction_result["last_insert_id"],
            "transaction_hash": new_transaction.transaction_hash,
            "transaction_status": "CONFIRMED"
        }


def get_blockchain_from_database():
    database_blocks = fetch_all("""
        SELECT
            id,
            block_number,
            previous_hash,
            block_hash,
            merkle_root,
            created_at
        FROM blocks
        ORDER BY block_number ASC
    """)

    blockchain = []

    for database_block in database_blocks:

        records = fetch_all("""
            SELECT
                certificate_id,
                transaction_type,
                certificate_hash,
                transaction_hash,
                recorded_at
            FROM blockchain_records
            WHERE block_id = %s
            ORDER BY id ASC
        """, (database_block["id"],))

        transactions = []

        for record in records:
            if record["recorded_at"] is None:
                raise ValueError(
                    "A blockchain transaction has no recorded timestamp."
                )

            transactions.append({
                "certificate_id": int(record["certificate_id"]),
                "certificate_hash": record["certificate_hash"],
                "transaction_type": record["transaction_type"],
                "timestamp": _database_timestamp(record["recorded_at"]),
                "transaction_hash": record["transaction_hash"]
            })

        block = Block(
            index=database_block["block_number"],
            transactions=transactions,
            previous_hash=database_block["previous_hash"],
            timestamp=_database_timestamp(database_block["created_at"])
        )

        # Retain stored values for integrity comparison.
        block.stored_block_hash = database_block["block_hash"]
        block.stored_merkle_root = database_block["merkle_root"]

        blockchain.append(block)

    return blockchain


def validate_database_blockchain():
    blocks = get_blockchain_from_database()

    if not blocks:
        return False

    for block in blocks:
        if block.merkle_root != block.stored_merkle_root:
            return False

        if block.block_hash != block.stored_block_hash:
            return False

    return validate_chain(blocks)
