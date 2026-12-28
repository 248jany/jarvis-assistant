import requests


class OllamaProvider:

    def __init__(self):
        self.base_url = "http://localhost:11434"
        self.model = "qwen2.5:3b"

    def ask(self, message: str) -> str:

        response = requests.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": message
                    }
                ],
                "stream": False,
                "format": "json"
            },
            timeout=120
        )

        response.raise_for_status()

        data = response.json()

        return data["message"]["content"]