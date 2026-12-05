# KubePilot Agent

KubePilot Agent 是一个 Kubernetes 节点巡检原型。它通过 DeepSeek 的工具调用查询节点列表、节点详情和事件，并在终端输出异常分析。当前三个查询工具均使用内置模拟数据，运行时无需 Kubernetes 集群、`kubectl` 或 kubeconfig。

## 技术栈

| 技术 | 用途 |
| --- | --- |
| Python 3.12 | 运行巡检脚本和工具分发逻辑 |
| `openai` | 通过 OpenAI 兼容接口调用 DeepSeek 模型 |
| `python-dotenv` | 从项目根目录的 `.env` 加载环境变量 |

## 目录结构

```text
kube-pilot-agent/
├── main.py                # 启动入口、模拟查询工具和工具调用循环
├── .vscode/
│   └── settings.json      # VS Code 工作区设置
├── .gitignore            # 排除本地配置、虚拟环境和编辑历史
└── README.md             # 项目说明
```

## 运行方式

在项目根目录打开 PowerShell，创建虚拟环境并安装依赖。这组命令直接使用虚拟环境里的 Python。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install openai python-dotenv
```

在项目根目录创建 `.env`，把 `your_api_key_here` 换成自己的 DeepSeek API Key。`.env` 已被 Git 忽略。

```dotenv
DEEPSEEK_API_KEY=your_api_key_here
```

`DEEPSEEK_BASE_URL` 和 `DEEPSEEK_MODEL` 可以按需覆盖。代码默认使用 `https://api.deepseek.com` 和 `deepseek-flash`。即使节点数据来自模拟工具，巡检仍会请求模型 API，需要网络和有效的 API Key。

```powershell
.\.venv\Scripts\python.exe main.py
```

脚本会自动发起一次巡检。模拟数据中的 `node02` 处于 `NotReady` 状态，可以在终端查看工具调用结果和最终分析。
