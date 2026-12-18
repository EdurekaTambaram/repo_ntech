
import uuid

from django.db import transaction

from certificates.db import fetch_one, fetch_all, execute

from certificates.services.blockchain_service import (
    record_certificate_transaction
)

from certificates.services.blockchain_service import (
    get_blockchain_from_database,
    validate_database_blockchain
)

from certificates.blockchain.validator import calculate_transaction_hash


def verify_certificate(certificate_number, submitted_hash):

    # 1. Find certificate
    certificate = fetch_one("""
        SELECT
            id,
            certificate_number,
            document_hash,
            file_path,
            status
        FROM certificates
        WHERE certificate_number = %s
    """, (certificate_number,))

    if not certificate:
        execute("""
            INSERT INTO verification_history (
                certificate_id,
                certificate_number,
                submitted_hash,
                verification_status,
                verification_message
            )
            VALUES (NULL, %s, %s, %s, %s)
        """, (
            certificate_number,
            submitted_hash,
            "NOT_FOUND",
            "Certificate not found."
        ))

        return {
            "status": "NOT_FOUND",
            "message": "Certificate not found."
        }

    certificate_id = certificate["id"]

    def save_history(status, message):
        execute("""
            INSERT INTO verification_history (
                certificate_id,
                certificate_number,
                submitted_hash,
                verification_status,
                verification_message
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (
            certificate_id,
            certificate_number,
            submitted_hash,
            status,
            message
        ))

        return {
            "status": status,
            "message": message,
            "certificate_number": certificate_number
        }

    # 2. Check certificate file hash
    if submitted_hash != certificate["document_hash"]:
        return save_history(
            "INVALID",
            "Certificate file has been modified."
        )

    # 3. Check certificate revocation
    if certificate["status"] == "REVOKED":
        return save_history(
            "REVOKED",
            "This certificate has been revoked."
        )

    # 4. Find confirmed issuance transaction
    issuance = fetch_one("""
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
    """, (certificate_id,))

    if not issuance or issuance["transaction_status"] != "CONFIRMED":
        return save_history(
            "INVALID",
            "Certificate issuance transaction is not confirmed."
        )

    # 5. Check blockchain record against certificate
    if (
        int(issuance["certificate_id"]) != int(certificate_id)
        or issuance["certificate_hash"] != certificate["document_hash"]
        or issuance["block_id"] is None
        or not issuance["transaction_hash"]
        or issuance["recorded_at"] is None
    ):
        return save_history(
            "INVALID",
            "Blockchain record does not match the certificate."
        )

    # 6. Validate complete blockchain
    try:
        if not validate_database_blockchain():
            return save_history(
                "INVALID",
                "Blockchain integrity validation failed."
            )

        # 7. Confirm issuance transaction exists in its block
        blocks = get_blockchain_from_database()

        matching_blocks = [
            block for block in blocks
            if block.index == int(
                fetch_one("""
                    SELECT block_number
                    FROM blocks
                    WHERE id = %s
                """, (issuance["block_id"],))["block_number"]
            )
        ]

        if not matching_blocks:
            return save_history(
                "INVALID",
                "Issuance block not found."
            )

        matching_transactions = [
            tx for tx in matching_blocks[0].transactions
            if (
                int(tx["certificate_id"]) == int(certificate_id)
                and tx["transaction_type"] == "CERTIFICATE_ISSUED"
                and tx["certificate_hash"] == certificate["document_hash"]
                and tx["transaction_hash"] == issuance["transaction_hash"]
            )
        ]

        if len(matching_transactions) != 1:
            return save_history(
                "INVALID",
                "Issuance transaction does not match the blockchain."
            )

    except Exception:
        return save_history(
            "INVALID",
            "Unable to validate blockchain integrity."
        )

    # 8. All checks passed
    return save_history(
        "VALID",
        "Certificate is authentic and blockchain verification successful."
    )


def create_certificate(
    student_id,
    certificate_name,
    issuing_organization,
    issue_date,
    file_path,
    document_hash,
    created_by=None
):
    with transaction.atomic():

        # Check whether student exists
        student = fetch_one(
            "SELECT id FROM students WHERE id = %s",
            (student_id,)
        )

        if not student:
            return {
                "success": False,
                "message": "Student not found."
            }

        # Generate a unique certificate number automatically
        certificate_number = (
            f"MNM-CERT-{issue_date.year}-{uuid.uuid4().hex.upper()}"
        )

        # Insert certificate
        result = execute(
            """
            INSERT INTO certificates (
                student_id,
                certificate_number,
                certificate_name,
                issuing_organization,
                issue_date,
                file_path,
                document_hash
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                student_id,
                certificate_number,
                certificate_name,
                issuing_organization,
                issue_date,
                file_path,
                document_hash
            )
        )

        certificate_id = result["last_insert_id"]

        # Record certificate issuance on the Python blockchain
        blockchain_result = record_certificate_transaction(
            certificate_id=certificate_id,
            certificate_hash=document_hash,
            transaction_type="CERTIFICATE_ISSUED",
            created_by=created_by
        )

        # Confirm blockchain transaction
        if (
            not blockchain_result
            or blockchain_result.get("transaction_status") != "CONFIRMED"
        ):
            raise Exception(
                "Certificate was saved, but blockchain recording failed."
            )

        return {
            "success": True,
            "message": "Certificate issued and recorded on blockchain successfully.",
            "certificate_id": certificate_id,
            "certificate_number": certificate_number,
            "blockchain": blockchain_result
        }


def get_all_certificates():

    return fetch_all(
        """
        SELECT
            c.id,
            c.student_id,
            s.register_number,
            u.full_name,
            c.certificate_number,
            c.certificate_name,
            c.issuing_organization,
            c.issue_date,
            c.file_path,
            c.document_hash,
            c.status,
            c.created_at,
            c.updated_at
        FROM certificates c
        INNER JOIN students s
            ON c.student_id = s.id
        INNER JOIN users u
            ON s.user_id = u.id
        ORDER BY c.id DESC
        """
    )


def get_certificate_by_id(certificate_id):

    return fetch_one(
        """
        SELECT
            c.id,
            c.student_id,
            s.register_number,
            u.full_name,
            c.certificate_number,
            c.certificate_name,
            c.issuing_organization,
            c.issue_date,
            c.file_path,
            c.document_hash,
            c.status,
            c.created_at,
            c.updated_at
        FROM certificates c
        INNER JOIN students s
            ON c.student_id = s.id
        INNER JOIN users u
            ON s.user_id = u.id
        WHERE c.id = %s
        """,
        (certificate_id,)
    )


def get_certificates_by_student(student_id):

    return fetch_all(
        """
        SELECT
            id,
            student_id,
            certificate_number,
            certificate_name,
            issuing_organization,
            issue_date,
            document_hash,
            status,
            created_at
        FROM certificates
        WHERE student_id = %s
        ORDER BY id DESC
        """,
        (student_id,)
    )


def get_certificate_by_number(certificate_number):

    return fetch_one(
        """
        SELECT
            id,
            student_id,
            certificate_number,
            certificate_name,
            issuing_organization,
            issue_date,
            document_hash,
            status
        FROM certificates
        WHERE certificate_number = %s
        """,
        (certificate_number,)
    )


def revoke_certificate(certificate_id, created_by=None):

    with transaction.atomic():

        # Lock the certificate row while revoking it
        certificate = fetch_one(
            """
            SELECT id, status, document_hash
            FROM certificates
            WHERE id = %s
            FOR UPDATE
            """,
            (certificate_id,)
        )

        if not certificate:
            return {
                "success": False,
                "message": "Certificate not found."
            }

        if certificate["status"] == "REVOKED":
            return {
                "success": False,
                "message": "Certificate is already revoked."
            }

        # Update certificate status
        execute(
            """
            UPDATE certificates
            SET status = 'REVOKED'
            WHERE id = %s
            """,
            (certificate_id,)
        )

        # Record revocation on the Python blockchain
        blockchain_result = record_certificate_transaction(
            certificate_id=certificate_id,
            certificate_hash=certificate["document_hash"],
            transaction_type="CERTIFICATE_REVOKED",
            created_by=created_by
        )

        return {
            "success": True,
            "message": "Certificate revoked and revocation recorded on blockchain successfully.",
            "certificate_id": certificate_id,
            "blockchain": blockchain_result
        }
