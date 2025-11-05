# tools/registry.py
"""
Tool registry for managing and dispatching tool calls.
"""
from typing import Dict, Callable, Any, Awaitable
from core.logger import log


class ToolRegistry:
    """Registry for managing available tools."""

    def __init__(self):
        self.tools: Dict[str, Callable[..., Awaitable[str]]] = {}

    def register(self, name: str, func: Callable[..., Awaitable[str]]):
        """
        Register a tool function.

        Args:
            name: Tool name (e.g., "calendar.list")
            func: Async function that returns a string result
        """
        self.tools[name] = func
        log.info(f"Registered tool: {name}")

    async def execute(self, name: str, args: Dict[str, Any]) -> str:
        """
        Execute a registered tool.

        Args:
            name: Tool name
            args: Tool arguments

        Returns:
            Tool execution result as string

        Raises:
            ValueError: If tool not found
            Exception: If tool execution fails
        """
        if name not in self.tools:
            available = ", ".join(self.tools.keys())
            raise ValueError(f"Tool '{name}' not found. Available: {available}")

        try:
            log.info(f"Executing tool: {name} with args: {args}")
            result = await self.tools[name](**args)
            log.info(f"Tool {name} result: {result[:100]}...")
            return result
        except TypeError as e:
            log.error(f"Tool {name} argument error: {e}")
            raise ValueError(f"Invalid arguments for tool '{name}': {e}")
        except Exception as e:
            log.error(f"Tool {name} execution error: {e}")
            raise


# Global registry instance
tool_registry = ToolRegistry()
