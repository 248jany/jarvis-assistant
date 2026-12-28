import os

from anthropic import Anthropic
from dotenv import load_dotenv


load_dotenv()


class ClaudeProvider:

    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")

        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not configured."
            )

        self.client = Anthropic(api_key=api_key)

    def ask(self, message: str) -> str:

        response = self.client.messages.create(
            model=os.getenv(
                "JARVIS_MODEL",
                "claude-sonnet-4-6"
            ),
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": message
                }
            ]
        )

        return response.content[0].text