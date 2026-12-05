import json
import logging
from time import perf_counter
from typing import Any

from app.agent.state import AgentState
from app.tools.dispatcher import ToolDispatcher, ToolExecution


logger = logging.getLogger(__name__)


class AgentRunner:
    """执行 LLM -> 工具 -> 工具结果回传的 Agent Loop。"""

    def __init__(
        self,
        client: Any,
        model: str,
        tool_schemas: list[dict[str, Any]],
        dispatcher: ToolDispatcher,
    ) -> None:
        self.client = client
        self.model = model
        self.tool_schemas = tool_schemas
        self.dispatcher = dispatcher

    def run(self, state: AgentState) -> AgentState:
        state.status = "running"

        while state.round_index < state.max_rounds:
            state.round_index += 1
            logger.info("========== Agent 第 %s 轮开始 ==========", state.round_index)

            assistant_message = self._request_llm(state, allow_tools=True)

            if not assistant_message.tool_calls:
                state.messages.append(assistant_message.model_dump(exclude_none=True))
                state.final_answer = assistant_message.content or ""
                state.status = "completed"
                logger.info("模型未请求新工具，Agent 任务完成")
                break

            # 先保存 assistant 的工具调用消息，再追加对应的 tool 结果消息。
            state.messages.append(assistant_message.model_dump(exclude_none=True))

            for tool_call in assistant_message.tool_calls:
                self._handle_tool_call(state, tool_call)

            logger.info(
                "========== Agent 第 %s 轮结束：本轮工具调用 %s 次 ==========",
                state.round_index,
                len(assistant_message.tool_calls),
            )
        else:
            # max_rounds 限制可调用工具的决策轮次；额外允许一次不带工具的总结请求。
            logger.warning(
                "已达到最大 Agent 决策轮次（%s），进入最终总结阶段",
                state.max_rounds,
            )
            state.status = "max_rounds_reached"
            final_message = self._request_llm(state, allow_tools=False)
            state.messages.append(final_message.model_dump(exclude_none=True))
            state.final_answer = final_message.content or ""
            state.status = "completed_after_limit"

        logger.info(
            "Agent 结束 | status=%s | rounds=%s | llm_requests=%s | tool_calls=%s",
            state.status,
            state.round_index,
            state.llm_request_count,
            len(state.tool_history),
        )
        return state

    def _request_llm(self, state: AgentState, allow_tools: bool):
        state.llm_request_count += 1
        request_number = state.llm_request_count

        request_args: dict[str, Any] = {
            "model": self.model,
            "messages": state.messages,
            "extra_body": {"thinking": {"type": "disabled"}},
        }
        if allow_tools:
            request_args["tools"] = self.tool_schemas
            request_args["tool_choice"] = "auto"

        logger.info(
            "LLM 请求 #%s | Agent round=%s | messages=%s | tools_enabled=%s",
            request_number,
            state.round_index,
            len(state.messages),
            allow_tools,
        )
        logger.debug(
            "LLM Request #%s messages:\n%s",
            request_number,
            json.dumps(state.messages, ensure_ascii=False, indent=2, default=str),
        )
        if allow_tools:
            logger.debug(
                "LLM Request #%s tool schemas:\n%s",
                request_number,
                json.dumps(self.tool_schemas, ensure_ascii=False, indent=2),
            )

        started_at = perf_counter()
        try:
            response = self.client.chat.completions.create(**request_args)
        except Exception:
            state.status = "failed"
            logger.exception("LLM 请求 #%s 失败", request_number)
            raise

        duration_ms = (perf_counter() - started_at) * 1000
        logger.info(
            "LLM API 请求完成 | request=%s | duration_ms=%.2f",
            request_number,
            duration_ms,
        )

        choice = response.choices[0]
        assistant_message = choice.message

        logger.info(
            "LLM 响应 #%s | finish_reason=%s | tool_calls=%s",
            request_number,
            choice.finish_reason,
            len(assistant_message.tool_calls or []),
        )

        if response.usage:
            usage = response.usage
            logger.info(
                "LLM Token 使用量 | prompt=%s | completion=%s | total=%s",
                usage.prompt_tokens,
                usage.completion_tokens,
                usage.total_tokens,
            )

        logger.debug(
            "LLM Response #%s content:\n%s",
            request_number,
            assistant_message.content or "<empty>",
        )

        for tool_call in assistant_message.tool_calls or []:
            logger.debug(
                "模型请求工具 | name=%s | arguments=%s | tool_call_id=%s",
                tool_call.function.name,
                tool_call.function.arguments,
                tool_call.id,
            )

        return assistant_message

    def _handle_tool_call(self, state: AgentState, tool_call: Any) -> None:
        tool_name = tool_call.function.name
        raw_arguments = tool_call.function.arguments or "{}"

        try:
            arguments = json.loads(raw_arguments)
            if not isinstance(arguments, dict):
                raise ValueError("工具参数必须是 JSON object")
            execution = self.dispatcher.execute(tool_name, arguments)
        except (json.JSONDecodeError, ValueError) as exc:
            error_message = f"工具参数解析失败：{exc}"
            logger.error(
                "工具参数无效 | tool=%s | raw_arguments=%s | error=%s",
                tool_name,
                raw_arguments,
                error_message,
            )
            execution = ToolExecution(
                tool_name=tool_name,
                arguments={},
                result={"error": error_message},
                success=False,
                duration_ms=0.0,
            )

        state.tool_history.append(
            {
                "round": state.round_index,
                "tool_name": execution.tool_name,
                "arguments": execution.arguments,
                "result": execution.result,
                "success": execution.success,
                "duration_ms": execution.duration_ms,
            }
        )

        # tool_call_id 用于将工具结果与上面的 assistant tool_call 对应起来。
        state.messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(
                    execution.result,
                    ensure_ascii=False,
                    default=str,
                ),
            }
        )
