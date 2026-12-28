import os

from dotenv import load_dotenv


load_dotenv()


class DatabaseConfig:
    def __init__(self):
        self.host = self._required("JARVIS_DB_HOST")
        self.port = self._required("JARVIS_DB_PORT")
        self.name = self._required("JARVIS_DB_NAME")
        self.user = self._required("JARVIS_DB_USER")
        self.password = self._required("JARVIS_DB_PASSWORD")

        if not self.port.isdigit():
            raise RuntimeError(
                "JARVIS_DB_PORT must be a valid number."
            )

        self.port = int(self.port)

    @staticmethod
    def _required(name: str) -> str:
        value = os.getenv(name)

        if value is None or not value.strip():
            raise RuntimeError(
                f"Required database configuration is missing: {name}"
            )

        return value

    def connection_info(self) -> dict:
        return {
            "host": self.host,
            "port": self.port,
            "dbname": self.name,
            "user": self.user,
            "password": self.password,
        }


db_config = DatabaseConfig()