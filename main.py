import os
import json

from dotenv import load_dotenv
from openai import OpenAI

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentState:

    # 对话上下文
    messages: list[dict[str, Any]] = field(default_factory=list)

    # 当前执行轮次
    round_index: int = 0

    # 最大执行轮次
    max_rounds: int = 5

    # Agent 运行状态
    status: str = "running"

    # 工具调用历史
    tool_history: list[dict[str, Any]] = field(default_factory=list)

    # 最终回答
    final_answer: str = ""


# ==========================================
# 1. 初始化配置
# ==========================================

load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key:
    raise RuntimeError("没有找到 DEEPSEEK_API_KEY，请检查 .env 文件")

client = OpenAI(
    api_key=api_key, base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
)

MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-flash")


# ==========================================
# 2. 定义一个模拟 Kubernetes 工具
# ==========================================


def get_nodes():
    """
    查询 Kubernetes 集群节点信息。

    当前使用 Mock 数据模拟真实集群。
    后续替换成 Kubernetes Python Client。
    """

    print("\n[Tool] 正在执行 get_nodes() ...")

    nodes = [
        {"name": "master", "status": "Ready", "cpu": "8", "memory": "16Gi"},
        {"name": "node01", "status": "Ready", "cpu": "16", "memory": "32Gi"},
        {"name": "node02", "status": "NotReady", "cpu": "16", "memory": "32Gi"},
    ]

    return nodes


def get_node_detail(node_name: str):
    """
    查询指定 Kubernetes 节点的详细状态。
    当前使用 Mock 数据。
    """

    print(f"\n[Tool] 正在查询节点详情：{node_name}")

    if node_name == "node02":
        return {
            "name": "node02",
            "status": "NotReady",
            "conditions": [
                {
                    "type": "Ready",
                    "status": "False",
                    "reason": "KubeletNotReady",
                    "message": "Kubelet stopped posting node status.",
                },
                {"type": "MemoryPressure", "status": "False"},
                {"type": "DiskPressure", "status": "False"},
                {"type": "PIDPressure", "status": "False"},
            ],
            "capacity": {"cpu": "16", "memory": "32Gi"},
        }

    return {
        "name": node_name,
        "status": "Ready",
        "conditions": [{"type": "Ready", "status": "True"}],
    }


def get_node_events(node_name: str):
    """
    查询指定 Kubernetes 节点的事件。
    当前使用 Mock 数据。
    """

    print(f"\n[Tool] 正在查询节点事件：{node_name}")

    if node_name == "node02":
        return [
            {
                "type": "Warning",
                "reason": "NodeNotReady",
                "message": "Node node02 status is now: NodeNotReady",
            },
            {
                "type": "Warning",
                "reason": "NodeStatusUnknown",
                "message": "Kubelet stopped posting node status.",
            },
        ]

    return []


# ==========================================
# 3. 向大模型声明工具
# ==========================================


tools = [
    {
        "type": "function",
        "function": {
            "name": "get_nodes",
            "description": "查询 Kubernetes 集群所有节点及其运行状态。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_node_detail",
            "description": "查询指定 Kubernetes 节点的详细状态，包括 Conditions、CPU和内存容量。发现 NotReady 节点后，应调用该工具进一步分析。",
            "parameters": {
                "type": "object",
                "properties": {
                    "node_name": {
                        "type": "string",
                        "description": "Kubernetes 节点名称",
                    }
                },
                "required": ["node_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_node_events",
            "description": "查询指定 Kubernetes 节点的相关事件，帮助分析节点异常原因。",
            "parameters": {
                "type": "object",
                "properties": {
                    "node_name": {
                        "type": "string",
                        "description": "Kubernetes 节点名称",
                    }
                },
                "required": ["node_name"],
            },
        },
    },
]


# ==========================================
# 4. 初始化对话上下文
# ==========================================

messages = [
    {
        "role": "system",
        "content": """
你是一个 Kubernetes 智能运维助手。

你的任务是检查 Kubernetes 集群状态，并分析发现的异常。

工作要求：

1. 用户要求检查集群时，首先调用 get_nodes。
2. 如果发现 NotReady 节点，进一步调用 get_node_detail 获取节点详情。
3. 根据节点详情，继续调用 get_node_events 查询相关事件。
4. 根据实际查询结果分析故障原因。
5. 如果证据不足，明确说明还需要哪些信息。
6. 不要将推测当成确定结论。
7. 不要编造工具返回的数据。
8. 完成诊断后，输出结构化的中文诊断报告。

当前接入的是模拟 Kubernetes 数据，报告中应明确说明数据来自模拟环境。
""",
    },
    {
        "role": "user",
        "content": "检查一下 Kubernetes 集群有没有异常，如果有，请分析异常原因。",
    },
]


# ==========================================
# 工具注册表
# ==========================================

TOOL_REGISTRY = {
    "get_nodes": get_nodes,
    "get_node_detail": get_node_detail,
    "get_node_events": get_node_events,
}


# ==========================================
# 工具分发器
# ==========================================


def execute_tool(tool_name: str, arguments: dict):
    """
    根据模型返回的工具名称，执行对应的 Python 函数。
    """

    print(f"\n[Dispatcher] 收到工具请求：{tool_name}")
    print(f"[Dispatcher] 工具参数：{arguments}")

    # 通过白名单查找函数
    tool_function = TOOL_REGISTRY.get(tool_name)

    if tool_function is None:
        return {"error": f"不允许调用工具：{tool_name}"}

    try:
        # 执行对应的 Python 函数
        result = tool_function(**arguments)

        return result

    except Exception as e:
        return {"error": f"{type(e).__name__}: {str(e)}"}


# ==========================================
# Agent Loop
# ==========================================


def run_agent(state: AgentState) -> AgentState:

    while state.round_index < state.max_rounds:

        state.round_index += 1

        print(f"\n========== Agent 第 {state.round_index} 轮 ==========")

        # 1. 请求大模型
        response = client.chat.completions.create(
            model=MODEL,
            messages=state.messages,
            tools=tools,
            tool_choice="auto",
            extra_body={"thinking": {"type": "disabled"}},
        )

        assistant_message = response.choices[0].message

        # 2. 判断是否需要继续调用工具
        if not assistant_message.tool_calls:

            state.final_answer = assistant_message.content or ""
            state.status = "completed"

            break

        # 3. 保存模型的工具调用请求
        state.messages.append(assistant_message.model_dump(exclude_none=True))

        # 4. 执行工具
        for tool_call in assistant_message.tool_calls:

            tool_name = tool_call.function.name

            arguments = json.loads(tool_call.function.arguments or "{}")

            result = execute_tool(tool_name, arguments)

            # 5. 记录工具执行历史
            state.tool_history.append(
                {
                    "round": state.round_index,
                    "tool_name": tool_name,
                    "arguments": arguments,
                    "result": result,
                    "success": not (isinstance(result, dict) and "error" in result),
                }
            )

            # 6. 将工具结果加入上下文
            state.messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

    else:

        # 达到最大轮次，进入总结阶段
        state.status = "max_rounds"

        final_response = client.chat.completions.create(
            model=MODEL,
            messages=state.messages,
            extra_body={"thinking": {"type": "disabled"}},
        )

        state.final_answer = final_response.choices[0].message.content or ""

        state.status = "completed_after_limit"

    return state


# 初始化 Agent 状态
state = AgentState(messages=messages.copy())

# 启动 Agent
state = run_agent(state)

# 输出结果
print("\n========== 最终诊断报告 ==========")
print(state.final_answer)

print("\n========== Agent 执行统计 ==========")
print("执行轮次：", state.round_index)
print("工具调用次数：", len(state.tool_history))
print("执行状态：", state.status)
