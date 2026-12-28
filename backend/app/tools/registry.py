from copy import copy


class ToolRegistry:
    """
    Central registry for JARVIS tools.

    Security principles:
    - Tool names must be valid and unique.
    - Existing tools cannot be silently replaced.
    - Duplicate registration fails closed.
    - Public tool metadata never exposes executable functions.
    - Internal tool functions are accessible only through
      controlled internal registry access.
    - Invalid tool definitions are rejected.
    - Tool execution is controlled by ToolExecutor.
    - The registry itself does not execute tools directly.
    - Internal registry state cannot be modified externally.
    """

    VALID_RISK_LEVELS = {
        "LOW",
        "MEDIUM",
        "HIGH",
        "CRITICAL"
    }

    def __init__(self):
        self._tools = {}

    @property
    def tools(self):
        """
        Return isolated public metadata.

        Executable functions are intentionally NOT exposed.
        """
        return {
            name: {
                key: copy(value)
                for key, value in tool.items()
                if key != "function"
            }
            for name, tool in self._tools.items()
        }

    def register(
        self,
        name: str,
        description: str,
        function,
        risk_level: str = "LOW",
        requires_approval: bool = False
    ):
        if not isinstance(name, str):
            raise TypeError(
                "Tool name must be a string."
            )

        if not name.strip():
            raise ValueError(
                "Tool name cannot be empty."
            )

        if name != name.strip():
            raise ValueError(
                "Tool name cannot contain leading or trailing whitespace."
            )

        if not isinstance(description, str):
            raise TypeError(
                "Tool description must be a string."
            )

        if not description.strip():
            raise ValueError(
                "Tool description cannot be empty."
            )

        if not callable(function):
            raise TypeError(
                "Tool function must be callable."
            )

        if not isinstance(risk_level, str):
            raise TypeError(
                "Risk level must be a string."
            )

        if risk_level not in self.VALID_RISK_LEVELS:
            raise ValueError(
                f"Invalid risk level: {risk_level}"
            )

        if not isinstance(requires_approval, bool):
            raise TypeError(
                "requires_approval must be a boolean."
            )

        if (
            risk_level in {"HIGH", "CRITICAL"}
            and requires_approval is not True
        ):
            raise ValueError(
                f"{risk_level}-risk tools must require approval."
            )

        if name in self._tools:
            raise ValueError(
                f"Tool '{name}' is already registered."
            )

        self._tools[name] = {
            "name": name,
            "description": description,
            "function": function,
            "risk_level": risk_level,
            "requires_approval": requires_approval
        }

    def get(self, name: str):
        """
        Return public tool metadata.

        The executable function is never exposed.
        """
        tool = self._tools.get(name)

        if tool is None:
            return None

        return {
            key: copy(value)
            for key, value in tool.items()
            if key != "function"
        }

    def get_internal(self, name: str):
        """
        Internal execution access.

        This method is intended only for ToolExecutor.

        It returns a copy of the tool metadata while preserving
        the registered function reference internally.
        """
        tool = self._tools.get(name)

        if tool is None:
            return None

        return copy(tool)

    def list_tools(self):
        """
        Return public metadata for all tools.

        Executable functions are never exposed.
        """
        return [
            {
                key: copy(value)
                for key, value in tool.items()
                if key != "function"
            }
            for tool in self._tools.values()
        ]