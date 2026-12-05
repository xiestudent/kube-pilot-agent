# KubePilot Agent

KubePilot Agent 是一个面向 Kubernetes 运维场景的 Agent 学习与实践项目。当前版本通过 DeepSeek 的工具调用查询节点列表、节点详情和事件，并在终端输出异常分析。

> 当前 Kubernetes 数据来自内置 Mock Provider，并非真实集群。运行时无需 Kubernetes 集群、kubectl 或 kubeconfig，但仍需要调用 DeepSeek API。

## 技术栈

| 技术 | 用途 |
| --- | --- |
| Python 3.12 | Agent 运行时与工具执行 |
| openai | 通过 OpenAI 兼容接口调用 DeepSeek |
| python-dotenv | 加载本地环境变量 |
| logging | 记录 Agent、LLM 和工具执行过程 |

## 项目结构

```text
kube-pilot-agent/
├── main.py
├── app/
│   ├── bootstrap.py             # 依赖组装与应用启动
│   ├── config.py                # 环境变量与配置校验
│   ├── agent/
│   │   ├── state.py             # Agent 运行状态
│   │   ├── prompts.py           # 系统提示词与初始上下文
│   │   └── runner.py            # Agent Loop 与模型交互
│   ├── llm/
│   │   └── deepseek.py          # DeepSeek 客户端
│   ├── tools/
│   │   ├── registry.py          # Tool Schema 与工具注册
│   │   ├── dispatcher.py        # 工具白名单分发、异常和耗时记录
│   │   └── kubernetes/
│   │       ├── nodes.py         # Kubernetes 节点工具
│   │       └── mock.py          # 模拟 Kubernetes 数据源
│   └── observability/
│       └── logging_config.py    # 统一日志配置
├── .env.example
├── requirements.txt
└── README.md
```

## 环境准备

建议使用 Python 3.12。在项目根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

复制 .env.example 为 .env，并填写自己的 DeepSeek API Key：

```dotenv
DEEPSEEK_API_KEY=your_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-flash
AGENT_MAX_ROUNDS=5
LLM_REQUEST_TIMEOUT=60
```

不要将包含真实 API Key 的 .env 提交到 Git。

## 运行

普通模式：

```powershell
.\.venv\Scripts\python.exe main.py
```

Debug 模式：

```powershell
.\.venv\Scripts\python.exe main.py --debug
```

Debug 模式会记录：
- 每轮 Agent 决策开始和结束；
- 每次 LLM 请求的上下文消息和工具 Schema；
- 模型响应、finish_reason、工具调用名称和参数；
- 工具执行结果、成功状态和耗时；
- LLM Token 使用量以及最终执行统计。

注意：Debug 日志可能包含提示词、用户输入和工具返回数据。接入真实集群后，应对敏感字段进行脱敏，避免在生产环境无控制地记录完整上下文。

## VS Code 断点调试

打开 Run and Debug，选择 KubePilot Agent (Debug) 配置。建议在以下位置设置断点：

1. app/agent/runner.py：_request_llm，观察发送给模型的 messages。
2. app/agent/runner.py：_handle_tool_call，观察模型返回的工具名称和参数。
3. app/tools/dispatcher.py：execute，观察工具分发与执行结果。
4. app/agent/state.py：查看 AgentState 在每轮执行后的变化。

## 当前能力与边界

- 支持多轮 LLM Tool Calling。
- 支持工具白名单分发。
- 支持 AgentState 和工具执行历史。
- 支持 INFO / DEBUG 两种日志级别。
- 支持 Mock Kubernetes 节点、节点详情和事件查询。
- 暂未接入真实 Kubernetes API、Prometheus、Pod 日志或自动修复能力。
