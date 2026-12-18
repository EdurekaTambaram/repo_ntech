
from django.core.files.storage import default_storage

from certificates.db import fetch_one, execute

from certificates.services.blockchain_service import (
    get_blockchain_from_database,
    validate_database_blockchain
)


def calculate_stored_file_hash(file_path):
    """
    Calculate SHA-256 hash of the actual PDF stored on the server.
    """

    import hashlib

    sha256 = hashlib.sha256()

    with default_storage.open(file_path, "rb") as file:
        while True:
            chunk = file.read(8192)

            if not chunk:
                break

            sha256.update(chunk)

    return sha256.hexdigest()


def verify_transaction_in_block(record, certificate_id, transaction_type,
                                certificate_hash, blocks):
    """
    Confirm that a database transaction exists in its corresponding block.
    """

    if not record:
        return False

    if (
        int(record["certificate_id"]) != int(certificate_id)
        or record["transaction_type"] != transaction_type
        or record["certificate_hash"] != certificate_hash
        or record["transaction_status"] != "CONFIRMED"
        or record["block_id"] is None
        or not record["transaction_hash"]
        or record["recorded_at"] is None
    ):
        return False

    database_block = fetch_one(
        """
        SELECT block_number
        FROM blocks
        WHERE id = %s
        """,
        (record["block_id"],)
    )

    if not database_block:
        return False

    matching_blocks = [
        block for block in blocks
        if block.index == int(database_block["block_number"])
    ]

    if len(matching_blocks) != 1:
        return False

    matching_transactions = [
        tx for tx in matching_blocks[0].transactions
        if (
            int(tx["certificate_id"]) == int(certificate_id)
            and tx["transaction_type"] == transaction_type
            and tx["certificate_hash"] == certificate_hash
            and tx["transaction_hash"] == record["transaction_hash"]
        )
    ]

    return len(matching_transactions) == 1


def verify_certificate(certificate_number, submitted_hash):

    # --------------------------------------------------
    # 1. Find certificate using certificate number
    # --------------------------------------------------

    certificate = fetch_one(
        """
        SELECT
            id,
            certificate_number,
            certificate_name,
            issuing_organization,
            issue_date,
            file_path,
            document_hash,
            status
        FROM certificates
        WHERE certificate_number = %s
        """,
        (certificate_number,)
    )

    # --------------------------------------------------
    # 2. Save verification history
    # --------------------------------------------------

    def save_history(status, message):

        execute(
            """
            INSERT INTO verification_history (
                certificate_id,
                certificate_number,
                submitted_hash,
                verification_status,
                verification_message
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                certificate["id"] if certificate else None,
                certificate_number,
                submitted_hash,
                status,
                message
            )
        )

        return {
            "status": status,
            "message": message,
            "certificate_number": certificate_number
        }

    if not certificate:
        return save_history(
            "NOT_FOUND",
            "Certificate not found."
        )

    certificate_id = certificate["id"]
    document_hash = certificate["document_hash"]

    # --------------------------------------------------
    # 3. Verify submitted PDF against database hash
    # --------------------------------------------------

    if submitted_hash != document_hash:
        return save_history(
            "INVALID",
            "Submitted certificate PDF does not match the issued document."
        )

    # --------------------------------------------------
    # 4. Verify actual stored PDF
    # --------------------------------------------------

    try:
        actual_stored_hash = calculate_stored_file_hash(
            certificate["file_path"]
        )

    except Exception:
        return save_history(
            "INVALID",
            "Original certificate file is missing or cannot be accessed."
        )

    if actual_stored_hash != document_hash:
        return save_history(
            "INVALID",
            "Original certificate file has been modified."
        )

    # --------------------------------------------------
    # 5. Validate complete blockchain
    # --------------------------------------------------

    try:
        if not validate_database_blockchain():
            return save_history(
                "INVALID",
                "Blockchain integrity validation failed."
            )

        blocks = get_blockchain_from_database()

    except Exception:
        return save_history(
            "INVALID",
            "Unable to validate blockchain integrity."
        )

    # --------------------------------------------------
    # 6. Verify certificate issuance transaction
    # --------------------------------------------------

    issuance = fetch_one(
        """
        SELECT
            id,
            certificate_id,
            transaction_type,
            certificate_hash,
            block_id,
            transaction_hash,
            transaction_status,
            recorded_at
        FROM blockchain_records
        WHERE certificate_id = %s
          AND transaction_type = 'CERTIFICATE_ISSUED'
        ORDER BY id ASC
        LIMIT 1
        """,
        (certificate_id,)
    )

    if not verify_transaction_in_block(
        issuance,
        certificate_id,
        "CERTIFICATE_ISSUED",
        document_hash,
        blocks
    ):
        return save_history(
            "INVALID",
            "Certificate issuance transaction is missing or invalid."
        )

    # --------------------------------------------------
    # 7. Check revocation status and blockchain record
    # --------------------------------------------------

    revocation = fetch_one(
        """
        SELECT
            id,
            certificate_id,
            transaction_type,
            certificate_hash,
            block_id,
            transaction_hash,
            transaction_status,
            recorded_at
        FROM blockchain_records
        WHERE certificate_id = %s
          AND transaction_type = 'CERTIFICATE_REVOKED'
        ORDER BY id DESC
        LIMIT 1
        """,
        (certificate_id,)
    )

    if certificate["status"] == "REVOKED":

        if not verify_transaction_in_block(
            revocation,
            certificate_id,
            "CERTIFICATE_REVOKED",
            document_hash,
            blocks
        ):
            return save_history(
                "INVALID",
                "Certificate revocation record is missing or invalid."
            )

        return save_history(
            "REVOKED",
            "Certificate has been revoked. Its original document and blockchain records are authentic."
        )

    if revocation:
        return save_history(
            "INVALID",
            "Certificate status does not match its blockchain revocation record."
        )

    # --------------------------------------------------
    # 8. All verification checks passed
    # --------------------------------------------------

    return save_history(
        "VALID",
        "Certificate is authentic. Document integrity and blockchain verification successful."
    )
