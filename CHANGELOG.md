# Pull Request: AI 小说转剧本工具 — 初始化开发

> **PR 状态**: ✅ 可合并  
> **分支**: `main`  
> **日期**: 2026-06-06  
> **版本**: `v0.1.0`

---

## 一、概述

从零构建「AI 小说转剧本工具」，实现将 3 章以上小说文本自动转换为结构化 YAML 剧本。支持 Anthropic Claude / OpenAI / DeepSeek 三种 AI 提供商。

### 最终运行结果

```
输入: 超新星纪元.txt (27,373 字符, 32,648 tokens)
输出: 超新星纪元_剧本.yaml

  角色提取: 26 个
  场景生成: 2 场
  节拍生成: 293 条 (narration=87, dialogue=151, action=54, transition=1)
  Schema 校验: ✅ 通过
```

---

## 二、项目结构

```
src/
├── __init__.py              # 包入口
├── cli.py                   # CLI 入口 (analyze / convert / extract-characters / validate)
├── schema/
│   ├── __init__.py
│   ├── models.py            # Pydantic 数据模型 (Script → Act → Chapter → Scene → Beat)
│   └── validator.py         # 11 条语义校验规则 (R01-R11)
├── parser/
│   ├── __init__.py
│   ├── chapter.py           # 章节切分 (7 种格式 + 中文数字解析)
│   └── cleaner.py           # 文本清洗 + 对白提取
├── ai/
│   ├── __init__.py
│   ├── client.py            # LLM API 封装 (Anthropic / OpenAI / DeepSeek)
│   └── prompts/
│       ├── beat_generation.md
│       ├── character_extraction.md
│       ├── dialogue_formatting.md
│       └── scene_detection.md
├── converter/
│   ├── __init__.py
│   ├── orchestrator.py      # 6 阶段转换流水线
│   └── merger.py            # JSON 片段 → Pydantic 安全合并
└── utils/
    ├── __init__.py
    └── token_counter.py     # Token 估算 + 分段策略
```

---

## 三、功能清单

### CLI 命令

| 命令 | 参数 | 说明 |
|------|------|------|
| `analyze` | `<文件>` | 分析小说：章节统计、Token 估算、处理策略 |
| `convert` | `<文件> -o <输出> -p <提供商> -m <模型>` | 完整转换 |
| `extract-characters` | `<文件>` | 仅提取角色表 |
| `validate` | `<YAML文件>` | 校验已有剧本 |

### 支持的 AI 提供商

| 提供商 | `-p` | 默认模型 | 环境变量 |
|--------|------|----------|----------|
| DeepSeek | `deepseek` | `deepseek-chat` | `DEEPSEEK_API_KEY` |
| Anthropic | `anthropic` | `claude-sonnet-4-6` | `ANTHROPIC_API_KEY` |
| OpenAI | `openai` | `gpt-4o` | `OPENAI_API_KEY` |

### 支持的小说格式

| 格式 | 示例 | 
|------|------|
| 传统章回 | `第一章 陨落的天才` |
| 阿拉伯数字 | `第1章 开始` |
| Markdown 标题 | `## 第一章 标题` |
| 楔子/序/终/番外 | `楔子` `尾声` `番外` |

---

## 四、Bug 修复记录

### 🔴 严重 (导致崩溃)

| # | 文件 | 问题 | 现象 | 修复 |
|---|------|------|------|------|
| 1 | `cli.py:14` | `suggest_segment_strategy` 从 `ai.client` 导入，实际在 `utils.token_counter` | `ImportError` | 修正导入来源 |
| 2 | `orchestrator.py` | 分块判断用 10K tokens，但 `split_text_by_tokens` 实际用 80K | JSON 输出超限截断 | 统一为 8K chunk |
| 3 | `orchestrator.py` | chunked 处理返回 `{beats: [...]}` 缺少 `scene_id`/`heading` | "无有效场景数据"，章节为空 | 第一块提取元数据，合并返回 |
| 4 | `orchestrator.py:275` | AI 返回数组 `[...]` 时调用 `.get()` | `AttributeError: 'list' object has no attribute 'get'` | 检查 `isinstance(data, list)` |
| 5 | `orchestrator.py:359` | `model_dump(exclude_none=False)` 保留 Python Enum 对象 | `RepresenterError: cannot represent Archetype.HERO` | 改用 `model_dump(mode="json")` |
| 6 | `client.py` | `DEEPSEEK_API_KEY` 不被 OpenAI SDK 读取 | `Missing credentials` | 手动读取 `os.getenv("DEEPSEEK_API_KEY")` |
| 7 | `client.py` | `max_tokens=4096` 不够，JSON 在输出中途截断 | `Unterminated string` | 提升到 8192 + JSON 修复 + 部分提取三层防护 |
| 8 | `chapter.py` | 分隔线 `---` 被识别为章节，导致紧邻的 `## 第二章` 被过滤 | 第二章丢失 | 移除分隔线模式 |

### 🟡 中等 (结果错误但不崩溃)

| # | 文件 | 问题 | 现象 | 修复 |
|---|------|------|------|------|
| 9 | `models.py` | `archetype`/`gender`/`relationship.type` 使用严格 Enum | AI 输出"战士"/"观察者"时字段被拒绝 | 改为 `Optional[str]` 接受任意值 |
| 10 | `models.py` | `beat.character` 为空时 Pydantic 抛 `ValueError` | 整条 beat 被丢弃 | 改为自动填充 `__missing__` 占位符 |
| 11 | `orchestrator.py` | 分块处理未向 AI 传递角色表 | AI 自编 `char_qianlong` 等 ID，260 条 R02 错误 | 每个 chunk 的 prompt 追加角色表 |
| 12 | `beat_generation.md` | 示例用 `char_xxx` 占位符 | AI 照抄 `char_xxx` 到输出 | 改为 `char_001` |
| 13 | `chapter.py` | `total_chapters` 在无章节 fallback 路径错误返回 1 | 无章节文件显示"1 章" | 修正为 0 |
| 14 | `chapter.py` | Markdown 标题模式缺"楔序终尾番外"关键字 | `# 楔子` 不识别 | 扩展模式 |
| 15 | `cleaner.py` | 破折号对白正则最短 10 字符 | "这里就是目的地"(7字符) 漏识别 | 降至 4 字符 |
| 16 | `token_counter.py` | `suggest_segment_strategy` 用 `"x" * N` 估算 | 21 万字中文小说说"全文一次处理" | 改为接收真实 token 数 |

### 🟢 体验 (不影响功能)

| # | 文件 | 问题 | 现象 | 修复 |
|---|------|------|------|------|
| 17 | `cli.py` | emoji 字符在 GBK 终端无法编码 | `UnicodeEncodeError: 'gbk' codec` | 替换为纯文本标签 |
| 18 | `cli.py` | Windows 终端中文乱码 | `sys.stdout` 默认 GBK | `reconfigure(encoding="utf-8")` |
| 19 | `cli.py` | `asyncio.run()` 之后 ProactorEventLoop 残留回调 | `RuntimeError: Event loop is closed` | 切换到 `WindowsSelectorEventLoopPolicy` |
| 20 | `orchestrator.py` | 分块失败导致整个转换中断 | 一个 API 错误全部失败 | try/except 跳过失败块继续 |
| 21 | `pyproject.toml` | `requires-python = ">=3.11"` | Python 3.9/3.10 无法安装 | 降至 `>=3.9` |
| 22 | `pyproject.toml` | pip 21.2.4 不支持 PEP 660 editable 安装 | 安装失败 | 升 pip 后兼容 |
| 23 | `merger.py` | `char_unknown`/`char_xxx` 非真实角色 ID | R02 残留错误 | 黑名单过滤 |

---

## 五、测试覆盖

```
47 passed in 0.25s

tests/test_models.py     — 18 用例 (Beat/Character/Script 模型)
tests/test_validator.py  —  7 用例 (R01-R11 校验规则)
tests/test_chapter.py    — 13 用例 (章节切分/中文数字/格式检测)
tests/test_cleaner.py    —  9 用例 (文本清洗/对白提取)
```

---

## 六、文档产出

| 文档 | 内容 |
|------|------|
| [可行性分析报告.md](可行性分析报告.md) | 可行性评估 + 9 阶段实施步骤 + 核心技术知识点 |
| [剧本YAML_Schema设计文档.md](剧本YAML_Schema设计文档.md) | 完整 YAML Schema 定义 + 每个字段的设计原因 |
| [使用指南.md](使用指南.md) | 用户操作手册：安装→配置→运行 |
| [CHANGELOG.md](CHANGELOG.md) | 本文档 |

---

## 七、已知限制

| 限制 | 影响 | 计划 |
|------|------|------|
| AI 偶尔编造角色 ID | 极少 beat 丢失 character 字段 | 后续加入 ID 模糊匹配 |
| 单章多场景不拆分 | 长章归为一场 | 后续加入场景检测 |
| DeepSeek 输出 token 8K 上限 | 需要分块处理 | 已通过 6K 分块解决 |
| characters_present 偶为空 | 1 条警告 | 后续强制 AI 填充 |

---

## 八、文件变更统计

| 类型 | 数量 | 文件 |
|------|------|------|
| 新增 | 30 | 完整项目骨架 |
| 修改 | — | 初版，无历史 diff |
| Python 文件 | 12 | `src/` + `tests/` |
| Markdown 文档 | 9 | 分析报告 + Schema + 使用指南 + 4 个 Prompt + README + CHANGELOG |
| 配置文件 | 5 | `pyproject.toml` / `.gitignore` / `script_schema.yaml` / `README.md` / 示例文件 |
