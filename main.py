import os
import json

from dotenv import load_dotenv
from openai import OpenAI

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


# ==========================================
# 3. 向大模型声明工具
# ==========================================

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_nodes",
            "description": (
                "获取 Kubernetes 集群所有节点的信息，"
                "包括节点名称、运行状态、CPU和内存容量。"
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    }
]


# ==========================================
# 4. 初始化对话上下文
# ==========================================

messages = [
    {
        "role": "system",
        "content": (
            "你是一个 Kubernetes 智能运维助手。"
            "当用户询问集群节点实时状态时，"
            "必须调用 get_nodes 工具获取数据，"
            "不能凭空编造集群信息。"
            "根据工具返回的数据，用中文回答。"
        ),
    },
    {
        "role": "user",
        "content": "帮我查询当前 Kubernetes 集群有多少个节点，分别是什么状态？",
    },
]


# ==========================================
# 5. 第一次请求：让模型决定是否调用工具
# ==========================================

print("正在请求 DeepSeek...")

response = client.chat.completions.create(
    model=MODEL,
    messages=messages,
    tools=tools,
    tool_choice="auto",
    extra_body={"thinking": {"type": "disabled"}},
)

assistant_message = response.choices[0].message


# ==========================================
# 6. 处理模型返回的工具调用
# ==========================================

if assistant_message.tool_calls:

    # 保存模型的工具调用消息
    messages.append(assistant_message.model_dump(exclude_none=True))

    for tool_call in assistant_message.tool_calls:

        tool_name = tool_call.function.name

        arguments = json.loads(tool_call.function.arguments or "{}")

        print(f"\n模型选择的工具：{tool_name}")
        print(f"工具参数：{arguments}")

        if tool_name == "get_nodes":
            result = get_nodes()
        else:
            raise ValueError(f"不允许调用该工具：{tool_name}")

        print("工具执行完成！")

        # 将工具执行结果返回给模型
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, ensure_ascii=False),
            }
        )

    # ======================================
    # 7. 第二次请求：模型根据工具结果回答
    # ======================================

    print("\n正在让模型分析节点数据...")

    final_response = client.chat.completions.create(
        model=MODEL, messages=messages, extra_body={"thinking": {"type": "disabled"}}
    )

    print("\n========== Agent 最终回答 ==========\n")

    print(final_response.choices[0].message.content)

else:
    print("模型没有调用工具：")
    print(assistant_message.content)
