from app.database.connection import get_connection


def initialize_database():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id BIGSERIAL PRIMARY KEY,
                    content TEXT NOT NULL,
                    memory_type VARCHAR(100) NOT NULL,
                    requester_id VARCHAR(255) NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )

        connection.commit()

    except Exception as error:
        connection.rollback()
        raise RuntimeError(
            "Unable to initialize the JARVIS memory database."
        ) from error

    finally:
        connection.close()