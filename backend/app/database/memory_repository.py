from app.database.connection import get_connection


def insert_memory(
    content: str,
    memory_type: str,
    requester_id: str,
):
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Memory content is required.")

    if not isinstance(memory_type, str) or not memory_type.strip():
        raise ValueError("Memory type is required.")

    if not isinstance(requester_id, str) or not requester_id.strip():
        raise ValueError("Requester ID is required.")

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO memories (
                    content,
                    memory_type,
                    requester_id
                )
                VALUES (%s, %s, %s)
                RETURNING id, content, memory_type,
                          requester_id, created_at;
                """,
                (
                    content,
                    memory_type,
                    requester_id,
                ),
            )

            row = cursor.fetchone()

        connection.commit()

        return {
            "id": row[0],
            "content": row[1],
            "memory_type": row[2],
            "requester_id": row[3],
            "created_at": row[4],
        }

    except Exception as error:
        connection.rollback()
        raise RuntimeError(
            "Unable to insert memory."
        ) from error

    finally:
        connection.close()
def get_memories(requester_id: str):
    if not isinstance(requester_id, str) or not requester_id.strip():
        raise ValueError("Requester ID is required.")

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    id,
                    content,
                    memory_type,
                    requester_id,
                    created_at
                FROM memories
                WHERE requester_id = %s
                ORDER BY created_at ASC;
                """,
                (requester_id,),
            )

            rows = cursor.fetchall()

        return [
            {
                "id": row[0],
                "content": row[1],
                "memory_type": row[2],
                "requester_id": row[3],
                "created_at": row[4],
            }
            for row in rows
        ]

    except Exception as error:
        raise RuntimeError(
            "Unable to retrieve memories."
        ) from error

    finally:
        connection.close()        