# AI 小说转剧本工具

将小说文本自动转换为结构化 YAML 剧本的 AI 辅助工具。支持 DeepSeek / Claude / OpenAI，内置 11 条校验规则保证输出质量。

---

## 实测效果

| 小说 | 规模 | 角色 | 场次 | 节拍 | 状态 |
|------|------|:--:|:--:|:--:|:--:|
| 《超新星纪元》(刘慈欣) | 27K 字 | 26 | 2 | 293 | [OK] Schema 校验通过 |
| 《龙族》(江南) | 40K 字 | 14 | 1 | 763 | [OK] Schema 校验通过 |

---

## 快速开始

```powershell
# 1. 进入项目目录
cd "d:/colude project/AIxiaoshuozhuanjuben"

# 2. 安装
pip install -e .
pip install openai      # DeepSeek 依赖

# 3. 分析小说（不需要 API 密钥，先看看效果）
python -m src.cli analyze examples/sample_novel.md

# 4. 设置密钥（去 platform.deepseek.com 免费注册获取）
$env:DEEPSEEK_API_KEY = "sk-你的密钥"

# 5. 转换
python -m src.cli convert examples/sample_novel.md -o output/剧本.yaml
```

---

## 命令一览

| 命令 | 需要 API | 说明 |
|------|:--:|------|
| `python -m src.cli analyze 小说.txt` | | 分析章节/字数/Token，推荐处理策略 |
| `python -m src.cli convert 小说.txt -o 剧本.yaml` | [OK] | 完整转换：小说 -> YAML 剧本 |
| `python -m src.cli extract-characters 小说.txt` | [OK] | 仅提取角色表 |
| `python -m src.cli validate 剧本.yaml` | | 校验已有剧本结构 |

## 转换参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `-o` | `剧本.yaml` | 输出文件路径 |
| `-p` / `--provider` | `deepseek` | AI 提供商：`deepseek` / `anthropic` / `openai` |
| `-m` / `--model` | `deepseek-chat` | 模型名称 |
| `--title` | 取文件名 | 剧本标题 |
| `--author` | 未知作者 | 原著作者 |
| `--act-structure` | `三幕` | 幕结构：`三幕` / `四幕` / `五幕` |
| `--dry-run` | — | 仅分析，不调用 AI |
| `--api-key` | 读环境变量 | 直接传密钥 |

## 环境变量

| 变量 | 提供商 | 价格 |
|------|--------|:--:|
| `DEEPSEEK_API_KEY` | DeepSeek（默认，推荐） | 极低 |
| `ANTHROPIC_API_KEY` | Anthropic Claude | 较高 |
| `OPENAI_API_KEY` | OpenAI | 较高 |

---

## 项目结构

```
├── src/
│   ├── schema/              # Pydantic 数据模型 + 11 条校验规则
│   ├── parser/               # 章节切分(7种格式) + 文本清洗 + 对白提取
│   ├── ai/                   # LLM 封装(3种提供商) + 4 套 Prompt 模板
│   │   └── prompts/
│   ├── converter/            # 6 阶段转换流水线 + 容错合并
│   ├── utils/                # Token 估算 + 分段策略
│   └── cli.py                # 命令行入口
├── tests/                    # 47 个测试用例
├── schemas/                  # JSON Schema 定义
├── examples/                 # 示例小说
├── output/                   # 生成的剧本 YAML
├── 可行性分析报告.md          # 技术/市场分析 + 实施步骤
├── 剧本YAML_Schema设计文档.md # 剧本格式定义 + 设计原因
├── 使用指南.md                # 用户操作手册
├── CHANGELOG.md              # 开发记录 + Bug 修复清单
├── pyproject.toml
└── README.md
```

## 输出剧本结构

```yaml
meta:                         # 剧本元信息
characters:                   # 角色表（姓名/别名/关系）
structure:
  acts:                       # 幕
    - chapters:               # 章
        - scenes:             # 场（地点/时间/环境）
            - beats:          # 节拍（剧本最小单元）
                type: narration | action | dialogue | transition
                character: char_001
                content: 对白或动作内容
                emotion: 情感标注
```

---

## 测试

```powershell
python -m pytest tests/ -q
```

```
tests/test_models.py     — 18 用例 (Beat / Character / Script 模型)
tests/test_validator.py  —  7 用例 (R01-R11 校验规则)
tests/test_chapter.py    — 13 用例 (章节切分 / 中文数字 / 格式检测)
tests/test_cleaner.py    —  9 用例 (文本清洗 / 对白提取)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
47 passed in 0.27s
```

## 项目规模

| 类型 | 规模 |
|------|------|
| Python 代码 | 2,810 行 |
| Markdown 文档 | 1,706 行 |
| 测试用例 | 47 个 |
| Prompt 模板 | 4 套 |
| 支持 AI 提供商 | 3 种 (DeepSeek / Claude / OpenAI) |
| Schema 校验规则 | 11 条 |

---

## 相关文档

| 文档 | 读给谁看 |
|------|----------|
| [使用指南.md](./使用指南.md) | 用户：从安装到输出，一步步操作 |
| [剧本YAML_Schema设计文档.md](./剧本YAML_Schema设计文档.md) | 开发者：剧本格式定义 + 每个字段的设计原因 |
| [可行性分析报告.md](./可行性分析报告.md) | 决策者：技术/市场可行性 + 9 阶段实施计划 |
| [CHANGELOG.md](./CHANGELOG.md) | Reviewer：完整开发记录 + 23 条 Bug 修复清单 |

## 许可证

MIT
## 项目DEMO视频演示
【6月7日】 https://www.bilibili.com/video/BV1WkE46PEnz/?share_source=copy_web&vd_source=fbebff46ad90de5fc5cdd6553cda8fbd