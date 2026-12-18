
from django.db import connection


def fetch_one(query, params=None):

    with connection.cursor() as cursor:
        cursor.execute(query, params or ())

        row = cursor.fetchone()

        if row is None:
            return None

        columns = [column[0] for column in cursor.description]

        return dict(zip(columns, row))


def fetch_all(query, params=None):

    with connection.cursor() as cursor:
        cursor.execute(query, params or ())

        rows = cursor.fetchall()

        columns = [column[0] for column in cursor.description]

        return [
            dict(zip(columns, row))
            for row in rows
        ]


def execute(query, params=None):

    with connection.cursor() as cursor:
        cursor.execute(query, params or ())

        return {
            "affected_rows": cursor.rowcount,
            "last_insert_id": cursor.lastrowid
        }

