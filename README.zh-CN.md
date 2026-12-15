# unvibe skills

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Agent Skills](https://img.shields.io/badge/Agent_Skills-Cursor_%7C_Claude_Code_%7C_Codex_%7C_Antigravity-1c1917)

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | **简体中文**

将任意代码库转换为按调用顺序阅读的单文件 HTML 导览，并可按需将源文件中的函数声明重排为调用顺序的 Agent Skills 集合。

`unvibe` 从入口函数（或整个仓库）出发追踪静态调用关系，生成一个自包含的 HTML 页面，内置固定文件树、步骤摘要、语句级悬停提示与标识符高亮。追踪结果反映静态调用顺序，不保证实际运行时执行顺序。

![unvibe HTML 导览示例](assets/example-walkthrough.png)

> *输出示例：随滚动同步高亮的左侧固定文件树、调用跳转标签（`→ N`）、带来源标注的语句级悬停/点击提示，以及双击标识符高亮（`config`）。*

## 技能一览

| 技能 | 功能 |
|-------|--------------|
| [`unvibe`](unvibe/SKILL.md) | 生成单个自包含 HTML 导览，包含文件树、目录、步骤摘要与语句级解释。 |
| [`unvibe-reflow`](unvibe-reflow/SKILL.md) | 在不改变行为的前提下按追踪到的调用顺序重排函数声明，并更新指定 HTML 中的行号引用。 |

两个技能均与语言和框架无关，解说文字会自动使用用户的语言。`unvibe-reflow` 会跳过可能影响声明顺序语义或无法确认安全的移动。请将两个目录并排安装，以便 `unvibe-reflow` 复用 `unvibe` 的追踪结果。

## 核心特性

- **单文件自包含 HTML**：无需 CDN、无需构建、无需本地服务器，直接在浏览器打开即可阅读。
- **固定文件树与目录**：随滚动自动高亮当前步骤，支持章节快速跳转。
- **分支步骤颜色区分**：将条件分支与异常/备选路径的步骤编号、文件树徽章和 `→ N` 链接以不同颜色与主流程区分开。
- **库与算法摘要标签页**：提供第二个标签页汇总追踪代码中使用的库列表与核心算法，并支持点击步骤编号直接跳转。
- **语句级解释**：支持悬停、点击/轻触及键盘（`Enter`/`Space`、`Esc`）查看每条语句的输入、输出、原因及来源（项目代码或外部库）。
- **双击标识符高亮**：双击任意变量名或函数名，即可高亮当前步骤内的所有引用位置。
- **高速确定性渲染器**：内置零依赖 Python 3.9+ 构建器（[`unvibe/scripts/render.py`](unvibe/scripts/render.py)），精准截取源码、转义 HTML 并静态校验引用、链接与 ID（无 Python 环境时自动回退为直接生成 HTML）。
- **安全重排**：逐文件移动并校验，具备声明顺序安全保护与失败自动回滚机制。

## 安装

将 `unvibe`（包含 `page.md`、`tone.md`、`scripts/render.py`）和 `unvibe-reflow` 两个目录复制到对应 Agent 的技能目录：

| Agent | 项目路径 | 用户路径 |
|---|---|---|
| Cursor | `.agents/skills/` 或 `.cursor/skills/` | `~/.agents/skills/` 或 `~/.cursor/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Antigravity | `.agents/skills/` | `~/.gemini/config/skills/`（旧路径：`~/.gemini/antigravity/skills/`） |

其他 IDE 请参考其 Agent Skills 发现路径。

如需关闭自动触发：
- **Cursor / Claude Code**：在各 `SKILL.md` frontmatter 中添加 `disable-model-invocation: true`。
- **Codex**：在各技能的 `agents/openai.yaml` 中设置 `policy.allow_implicit_invocation: false`。

## 使用方法

以下示例均为自然语言提示词，而非终端命令：

| 提示词 | 范围 |
|---------|-------|
| `unvibe <函数名>` | 从指定函数出发，按主路径深度优先追踪项目内部调用。 |
| `unvibe start` | 从程序入口点出发，按主路径深度优先追踪项目内部调用。 |
| `unvibe all` | 追踪整个项目的全部调用关系（包含分支与异常路径），并标注未解析的动态调用。 |
| `unvibe-reflow` | 基于已有 unvibe HTML 或调用追踪列表重排函数声明。 |

显式调用技能时，Codex 使用 `$unvibe start`，Cursor、Claude Code 与 Antigravity 使用 `/unvibe start`（`unvibe-reflow` 同理）。

未指定范围时，`unvibe` 会在追踪前询问一次：从已识别入口（`start`）还是整个代码库（`all`）开始。若存在多个入口且无默认入口，也会请用户选择。输出默认保存在 `.docs/YYYY-MM-DD-HHMM-<entry>-flow.html`。

### 页面交互

| 操作 | 效果 |
|---|---|
| 悬停语句 | 显示带来源标注的浮动说明 |
| 点击 / 轻触 / `Enter` / `Space` | 固定或取消固定当前语句说明 |
| 双击标识符 | 高亮当前步骤内所有同名变量或函数 |
| 悬停 `→ N`、树/摘要编号或调用方行 | 预览目标步骤代码或调用语句（`render.py`） |
| 点击调用方行 | 滚动跳转到调用语句（有多个调用方时弹出选择菜单）（`render.py`） |
| 点击已链接的函数名 | 打开定义浮层并提供跳转按钮（`Ctrl`/`Cmd`+点击直接跳转）（`render.py`） |
| 点击 `→ N` 标签 | 跳转到被调用步骤 |
| `Esc` | 关闭固定提示并清除标识符高亮 |

## 工作流

```mermaid
flowchart LR
  A[选择范围] --> B[追踪调用关系]
  B --> C[生成 HTML<br/>render.py 或 page.md + tone.md]
  C --> D[校验文案、引用与链接]
  D -.可选.-> E[unvibe-reflow]
```

## 文件结构

- `unvibe/SKILL.md`：范围选择、静态调用追踪、生成与最终检查流程
- `unvibe/page.md`：HTML/CSS/JS 规范、无障碍交互与引用校验规则
- `unvibe/tone.md`：标题、摘要与语句提示的文案规范
- `unvibe/scripts/render.py`：零依赖 Python 3.9+ HTML 构建器与静态引用/链接校验器
- `unvibe-reflow/SKILL.md`：安全函数重排与引用更新流程

## 许可证

[MIT](LICENSE)
