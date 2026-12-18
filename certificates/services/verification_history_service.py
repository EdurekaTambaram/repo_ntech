from certificates.db import fetch_all


def get_verification_history():
    return fetch_all("""
        SELECT
            id,
            certificate_number,
            submitted_hash,
            verification_status,
            verification_message,
            verified_at
        FROM verification_history
        ORDER BY verified_at DESC, id DESC
    """)