# DND_Agent

[English](./README_EN.md) | 简体中文

> [!WARNING]
> 本项目目前仍是半成品，仅完成会话控制与掷骰的基础闭环，尚不足以完整开展一局游戏。

基于 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 的 AI 龙与地下城（D&D）主持人插件。当前版本完成了 DND 会话的基础闭环：会话控制、骰子工具、自定义规则 Agent 与叙事生成。

## 当前进度

| 能力 | 状态 |
| --- | --- |
| `/dnd start` / `/dnd quit` 会话控制 | ✅ 已实现 |
| `/dnd roll` 骰子表达式与格式化结果 | ✅ 已实现 |
| 会话内自然语言行动交给自定义 Agent | ✅ 已实现 |
| Agent 按需调用 `roll` 工具掷骰 | ✅ 已实现 |
| `llm_generate` 完成行动理解与叙事 | ✅ 已实现 |
| 角色卡、场景状态、战斗流程、存档 | 🚧 待实现 |

## 环境要求

- AstrBot：开发与验证环境为 **4.29.0**，其他版本未验证。
- Python：`>=3.12,<3.13`。
- 模型：需要支持工具调用（function calling），因为 DND 行动由自定义 Agent 处理。

## 安装

方式一：在 AstrBot WebUI 的插件页面通过仓库地址安装。

方式二：手动克隆到 AstrBot 的插件目录：

```bash
cd AstrBot/data/plugins
git clone https://github.com/SakiyaYue/astrbot_plugin_dnd_llm
```

重启 AstrBot 或在 WebUI 中重载插件。若依赖未自动安装，执行：

```bash
pip install -r requirements.txt
```

## 使用

1. 在 WebUI 中配置一个支持工具调用的聊天模型。
2. 私聊直接发送 `/dnd start`；群聊需要 @机器人或使用唤醒前缀。会话开始后，后续消息无需再次 @。
3. 发送自然语言行动，例如“我推开桌子，检查墙上的裂缝”，或使用 `/dnd roll 2d6+3` 直接掷骰。
4. 发送 `/dnd quit` 结束会话。

### 命令

| 命令 | 会话内 | 会话外 |
| --- | --- | --- |
| `/dnd start` | — | 开启会话控制，进入 DND 游戏循环 |
| `/dnd roll <表达式>` | 掷骰并返回格式化结果 | 提示先发送 `/dnd start` |
| `/dnd quit` | 结束会话 | 提示当前没有进行中的会话 |

单独发送 `/dnd` 会由 AstrBot 输出该命令组的树形结构。

### 会话行为

- 会话超时时间为 300 秒，每次有效输入会重置计时。
- 超时后自动退出，并提示“DND 会话已超时，自动退出。”
- 会话内所有消息会先被会话控制接管，因此 `/dnd quit` 由游戏循环直接识别。
- 非指令输入的处理流程：
  1. `agent_judge` 以“你是龙与地下城游戏中的规则引擎”为系统提示调用 `tool_loop_agent()`，挂载 `roll` 工具，由 Agent 判断是否需要掷骰。
  2. `agent_narrate` 调用 `llm_generate()`，以主持人人格结合玩家行动与规则结果，完成行动理解与叙事，并发送给玩家。

## 骰子表达式

格式：`<数量>d<面数>[kh|kl<保留数量>][+/-修正值]`

| 示例 | 含义 |
| --- | --- |
| `1d20` | 投 1 个 20 面骰 |
| `2d6+3` | 投 2 个 6 面骰并加 3 |
| `4d6kh3` | 投 4 个 6 面骰，保留最高的 3 个 |
| `5d10kl2+1` | 投 5 个 10 面骰，保留最低的 2 个并加 1 |

限制：

- 投掷数量 1～100。
- 支持面数：4、6、8、10、12、20、100。
- 保留数量必须在 1 到投掷数量之间。
- 非法表达式、面数或保留数量会返回明确的错误提示。

## 项目结构

| 路径 | 说明 |
| --- | --- |
| `main.py` | 插件入口、命令组与会话控制 |
| `agents/agent_judge.py` | 规则引擎 Agent（`tool_loop_agent` + `roll` 工具） |
| `agents/agent_narrate.py` | 叙事 Agent（`llm_generate`） |
| `tools/tools_rule.py` | 规则引擎 Agent 使用的 `roll` 工具 |
| `core/orchestrator.py` | DND 会话输入解析与单轮编排（quit / roll / action / empty） |
| `engine/dice.py` | 骰子解析、投掷、结果格式化 |
| `model/model_dice.py` | 骰子输入与结果的 Pydantic 模型 |
| `test/` | 骰子、格式化与输入解析的单元测试 |

## 开发与测试

```bash
uv run pytest test -q
uv run ruff check .
```

也可以使用项目虚拟环境：

```bash
.venv/Scripts/python.exe -m pytest test -q
.venv/Scripts/ruff.exe check main.py core engine test
```

## 已知限制

- 规则引擎与主持人的提示词为临时版本，后续会迭代。
- 尚无角色卡、场景状态、战斗流程与持久化存储。
- 会话位于内存中，AstrBot 重启后不会保留。
- 同一聊天同时只维护一个会话等待器。

## 许可证

本项目使用 [GNU Affero General Public License v3.0](./LICENSE)。
