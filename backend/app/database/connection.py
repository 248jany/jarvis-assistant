import psycopg

from app.database.config import db_config


def get_connection():
    try:
        return psycopg.connect(
            host=db_config.host,
            port=db_config.port,
            dbname=db_config.name,
            user=db_config.user,
            password=db_config.password,
        )

    except Exception as error:
        raise RuntimeError(
            "Unable to connect to the JARVIS database."
        ) from error