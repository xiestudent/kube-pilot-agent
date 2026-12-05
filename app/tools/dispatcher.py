import json
import logging
from dataclasses import dataclass
from time import perf_counter
from typing import Any, Callable


logger = logging.getLogger(__name__)


@dataclass
class ToolExecution:
    tool_name: str
    arguments: dict[str, Any]
    result: Any
    success: bool
    duration_ms: float


class ToolDispatcher:
    """只允许执行注册表白名单中的工具。"""

    def __init__(self, registry: dict[str, Callable[..., Any]]) -> None:
        self.registry = registry

    def execute(self, tool_name: str, arguments: dict[str, Any]) -> ToolExecution:
        logger.info("Tool started | name=%s", tool_name)
        logger.debug(
            "Tool arguments | name=%s | arguments=%s",
            tool_name,
            json.dumps(arguments, ensure_ascii=False, indent=2, default=str),
        )

        tool_function = self.registry.get(tool_name)
        if tool_function is None:
            result = {"error": f"不允许调用工具：{tool_name}"}
            logger.warning("Tool rejected | name=%s | not in allow-list", tool_name)
            return ToolExecution(
                tool_name=tool_name,
                arguments=arguments,
                result=result,
                success=False,
                duration_ms=0.0,
            )

        started_at = perf_counter()
        try:
            result = tool_function(**arguments)
            success = not (isinstance(result, dict) and "error" in result)
            if success:
                logger.info("Tool completed | name=%s", tool_name)
            else:
                logger.warning("Tool returned an error | name=%s | result=%s", tool_name, result)
        except Exception as exc:
            success = False
            result = {"error": f"{type(exc).__name__}: {exc}"}
            logger.exception("Tool execution failed | name=%s", tool_name)

        duration_ms = (perf_counter() - started_at) * 1000
        logger.info(
            "Tool execution metrics | name=%s | success=%s | duration_ms=%.2f",
            tool_name,
            success,
            duration_ms,
        )
        logger.debug(
            "Tool result | name=%s:\n%s",
            tool_name,
            json.dumps(result, ensure_ascii=False, indent=2, default=str),
        )

        return ToolExecution(
            tool_name=tool_name,
            arguments=arguments,
            result=result,
            success=success,
            duration_ms=duration_ms,
        )
