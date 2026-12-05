import logging

from app.agent.prompts import build_initial_messages
from app.agent.runner import AgentRunner
from app.agent.state import AgentState
from app.config import load_settings
from app.llm.deepseek import create_client
from app.tools.dispatcher import ToolDispatcher
from app.tools.kubernetes.mock import MockKubernetesProvider
from app.tools.registry import build_tool_registry


logger = logging.getLogger(__name__)


def run() -> AgentState:
    """组装应用依赖并执行一次 Kubernetes 巡检任务。"""
    settings = load_settings()

    logger.info("========== KubePilot Agent 启动 ==========")
    logger.info("Model: %s | Max rounds: %s", settings.model, settings.max_rounds)
    logger.info("Kubernetes data provider: Mock（模拟数据）")

    client = create_client(settings)

    # 当前使用 Mock Provider。以后接入真实集群时，只需替换 Provider。
    kubernetes_provider = MockKubernetesProvider()
    tool_schemas, tool_registry = build_tool_registry(kubernetes_provider)
    dispatcher = ToolDispatcher(tool_registry)

    state = AgentState(
        messages=build_initial_messages(),
        max_rounds=settings.max_rounds,
    )

    runner = AgentRunner(
        client=client,
        model=settings.model,
        tool_schemas=tool_schemas,
        dispatcher=dispatcher,
    )
    state = runner.run(state)

    print("\n========== 最终诊断报告 ==========")
    print(state.final_answer or "Agent 未生成最终回答")

    total_tool_duration = sum(item["duration_ms"] for item in state.tool_history)
    print("\n========== Agent 执行统计 ==========")
    print(f"Agent 决策轮次：{state.round_index}")
    print(f"LLM 请求次数：{state.llm_request_count}")
    print(f"工具调用次数：{len(state.tool_history)}")
    print(f"工具累计耗时：{total_tool_duration:.2f} ms")
    print(f"执行状态：{state.status}")

    logger.info("========== KubePilot Agent 执行结束 ==========")
    return state
