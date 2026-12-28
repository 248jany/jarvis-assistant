import json

from app.llm.ollama import OllamaProvider
from app.tools.registry import ToolRegistry
from app.execution.executor import ToolExecutor
from app.memory.memory import MemoryStore


class JarvisAgent:

    def __init__(
        self,
        registry: ToolRegistry,
        executor: ToolExecutor
    ):
        self.llm = OllamaProvider()
        self.registry = registry
        self.executor = executor
        self.memory = MemoryStore()

    def process(
        self,
        user_message: str,
        requester_id: str
    ):

        # 1. Retrieve relevant memories
        memory_results = self.memory.search(
            user_message,
            requester_id
        )

        relevant_memories = [
            result["memory"]["content"]
            for result in memory_results[:5]
        ]

        memory_context = "\n".join(
            f"- {memory}"
            for memory in relevant_memories
        )

        if not memory_context:
            memory_context = "No relevant memories found."

        # 2. Get available tools
        tools = self.registry.list_tools()

        tool_descriptions = json.dumps(
            tools,
            indent=2
        )

        # 3. Ask local AI to reason
        prompt = f"""
You are JARVIS, a controlled agentic AI system.

Available tools:

{tool_descriptions}

Relevant memories:

{memory_context}

User request:

{user_message}

Decide whether a tool is needed.

If a tool is needed, respond with this JSON structure:

{{
    "action": "tool",
    "tool_name": "get_current_time",
    "arguments": {{}}
}}

If no tool is needed, respond with this JSON structure:

{{
    "action": "respond",
    "message": "your response"
}}

IMPORTANT RULES:

- "action" MUST be exactly "tool" or "respond".
- Never put the tool name inside "action".
- Put the tool name inside "tool_name".
- "tool_name" MUST exactly match an available tool.
- "arguments" MUST be a JSON object.
- Never invent tools.
- Never invent tool results.
- Never claim an action was performed unless the execution system performed it.
- Respond ONLY with valid JSON.
"""

        decision_raw = self.llm.ask(prompt)

        # 4. Parse AI decision
        try:
            decision = json.loads(decision_raw)

        except json.JSONDecodeError:

            return {
                "success": False,
                "status": "INVALID_LLM_RESPONSE",
                "raw_response": decision_raw
            }

        # 5. Validate action
        action = decision.get("action")

        if action not in ["tool", "respond"]:

            return {
                "success": False,
                "status": "UNKNOWN_ACTION",
                "decision": decision
            }

        # 6. Normal response
        if action == "respond":

            response = decision.get(
                "message",
                ""
            )

            self.memory.add(
                f"User: {user_message}",
                "conversation",
                requester_id
            )

            self.memory.add(
                f"JARVIS: {response}",
                "conversation",
                requester_id
            )

            return {
                "success": True,
                "status": "RESPONDED",
                "response": response
            }

        # 7. Tool execution
        if action == "tool":

            tool_name = decision.get("tool_name")

            arguments = decision.get(
                "arguments",
                {}
            )

            if not tool_name:

                return {
                    "success": False,
                    "status": "MISSING_TOOL_NAME",
                    "decision": decision
                }

            if not isinstance(arguments, dict):

                return {
                    "success": False,
                    "status": "INVALID_TOOL_ARGUMENTS",
                    "tool_name": tool_name,
                    "arguments": arguments
                }

            # Execute ONLY through the controlled executor.
            # The authenticated requester identity is passed
            # into the security boundary.
            tool_result = self.executor.execute(
                tool_name,
                requester_id=requester_id,
                **arguments
            )

            # 8. Generate final response
            response = self._respond_with_result(
                user_message,
                tool_result
            )

            # 9. Store memory
            self.memory.add(
                f"User requested: {user_message}",
                "conversation",
                requester_id
            )

            self.memory.add(
                f"Tool used: {tool_name}",
                "action",
                requester_id
            )

            return response

        return {
            "success": False,
            "status": "UNKNOWN_ACTION",
            "decision": decision
        }

    def _respond_with_result(
        self,
        user_message: str,
        tool_result: dict
    ):

        prompt = f"""
You are JARVIS.

The user asked:

{user_message}

The controlled execution system produced this result:

{json.dumps(tool_result, indent=2)}

Respond naturally and professionally.

Rules:

- Only describe what the execution result confirms.
- Do not invent additional actions.
- Do not claim success if the tool failed.
"""

        response = self.llm.ask(prompt)

        return {
            "success": True,
            "status": "COMPLETED",
            "response": response,
            "tool_result": tool_result
        }
