# AI 小说转剧本工具

将小说文本自动转换为结构化 YAML 剧本的 AI 辅助工具。项目目前包含 CLI 转换能力、FastAPI 后端、Vue 3 前端工作台，以及初步的 Agent 异步任务流。

当前 Web 版重点体验：

- Vue 3 + Vite 前端工作台
- 首页背景图、粒子光线和 GSAP 过渡动画
- Agent 工作流时间线：任务 ID、实时步骤、进度、日志
- 异步任务 API：创建任务、查询状态、SSE 事件流、确认、修订
- 每一步 artifacts 落盘，便于查看中间结果和调试
- YAML 校验与下载

---

## 快速开始

### 一键启动 Web 工作台

Windows 下直接双击：

```text
一键启动.bat
```

或手动启动：

```powershell
cd "D:\colude project\AIxiaoshuozhuanjuben"
python run_web.py
```

默认访问地址：

- 首页：<http://127.0.0.1:8765/>
- Agent 工作台：<http://127.0.0.1:8765/app>

`run_web.py` 会自动检查 Vue 构建产物。如果 `frontend/src`、`package.json`、`vite.config.js` 等文件比 `frontend/dist` 更新，会自动执行 `npm run build` 后再启动后端。

### 首次安装依赖

```powershell
pip install -e ".[web,deepseek]"
cd frontend
npm install
npm run build
```

### 命令行使用

```powershell
# 分析小说，不需要 API Key
python -m src.cli analyze examples/sample_novel.md

# 设置 DeepSeek API Key
$env:DEEPSEEK_API_KEY = "sk-你的密钥"

# 转换小说为 YAML 剧本
python -m src.cli convert examples/sample_novel.md -o output/剧本.yaml
```

---

## Web Agent 工作流

传统同步 `/api/convert` 已保留兼容，但推荐使用新的异步 Agent 任务系统：

1. 上传小说并创建任务
2. 后端生成任务计划
3. 前端通过 SSE 接收实时进度
4. Agent 按步骤分析、抽取角色、生成草稿、校验、导出
5. 中间产物写入 `output/jobs/{job_id}/`
6. 前端展示最终 YAML、校验报告和 artifacts

### 主要 API

| API | 方法 | 说明 |
|---|---:|---|
| `/api/jobs` | POST | 创建异步 Agent 转换任务 |
| `/api/jobs/{job_id}` | GET | 查询任务状态、结果和产物 |
| `/api/jobs/{job_id}/events` | GET | SSE 进度流 |
| `/api/jobs/{job_id}/artifacts` | GET | 查看任务 artifacts |
| `/api/jobs/{job_id}/approve` | POST | 确认继续 |
| `/api/jobs/{job_id}/revise` | POST | 提交修订意见 |
| `/api/convert` | POST | 兼容旧接口，内部会创建 Agent job |
| `/api/analyze` | POST | 小说文本分析 |
| `/api/validate` | POST | 上传 YAML 校验 |
| `/api/download` | GET | 下载生成文件 |

### Artifact 输出

每个任务会在独立目录保存状态和中间产物：

```text
output/jobs/{job_id}/
├── state.json
├── events.jsonl
├── analysis.json
├── characters.json
├── chapters_raw.json
├── draft_script.json
├── validation_report.json
└── final.yaml
```

---

## 前端说明

前端位于 `frontend/`，采用：

- Vue 3
- Vite
- Pinia
- Vue Router
- GSAP
- Canvas 粒子背景

核心页面：

```text
frontend/src/
├── views/
│   ├── SplashScreen.vue     # 首页：背景图、粒子、光线、进入动画
│   └── AppLayout.vue        # Agent 工作台布局
├── components/
│   ├── RightPanel.vue       # 中间结果、空状态、转换结果
│   ├── JobTimeline.vue      # Agent 任务 ID、步骤、进度、日志、artifacts
│   ├── ActionBar.vue        # 分析、启动 Agent、校验
│   ├── SidePanel.vue        # 上传、统计、AI 配置
│   └── ...
├── stores/
│   ├── useAgentStore.js     # 异步任务和 SSE 状态
│   ├── useNovelStore.js     # 小说分析、结果、校验
│   ├── useConvertStore.js   # AI 配置
│   └── useUIStore.js        # 标签页等 UI 状态
└── assets/style.css
```

开发模式：

```powershell
cd frontend
npm run dev
```

生产构建：

```powershell
cd frontend
npm run build
```

后端会优先服务 `frontend/dist`。如果构建产物不存在，才会回退到旧版 `src/web/templates/index.html`。

---

## 命令一览

| 命令 | 需要 API | 说明 |
|---|:---:|---|
| `python -m src.cli analyze 小说.txt` | 否 | 分析章节、字数、Token，推荐处理策略 |
| `python -m src.cli convert 小说.txt -o 剧本.yaml` | 是 | 完整转换：小说 -> YAML 剧本 |
| `python -m src.cli extract-characters 小说.txt` | 是 | 仅提取角色表 |
| `python -m src.cli validate 剧本.yaml` | 否 | 校验已有剧本结构 |

### 转换参数

| 参数 | 默认值 | 说明 |
|---|---|---|
| `-o` | `剧本.yaml` | 输出文件路径 |
| `-p` / `--provider` | `deepseek` | AI 提供商：`deepseek` / `anthropic` / `openai` |
| `-m` / `--model` | `deepseek-chat` | 模型名称 |
| `--title` | 取文件名 | 剧本标题 |
| `--author` | 未知作者 | 原著作者 |
| `--act-structure` | `三幕` | 幕结构：`三幕` / `四幕` / `五幕` |
| `--dry-run` | - | 仅分析，不调用 AI |
| `--api-key` | 读环境变量 | 直接传密钥 |

### 环境变量

| 变量 | 提供商 |
|---|---|
| `DEEPSEEK_API_KEY` | DeepSeek，默认推荐 |
| `ANTHROPIC_API_KEY` | Anthropic Claude |
| `OPENAI_API_KEY` | OpenAI |

---

## 项目结构

```text
├── frontend/                 # Vue 3 前端工作台
│   ├── src/
│   └── dist/                 # Vite 构建产物，由 FastAPI 服务
├── src/
│   ├── agent/                # Agent session/state/planner/prompt
│   ├── ai/                   # LLM 客户端和 Prompt 模板
│   ├── converter/            # 转换流水线和修复循环
│   ├── parser/               # 文本清洗、章节切分、对白提取
│   ├── schema/               # Pydantic 数据模型和校验规则
│   ├── utils/                # Token 估算和分段策略
│   ├── web/                  # FastAPI 服务、旧 HTML、静态资源
│   └── cli.py                # CLI 入口
├── output/
│   ├── jobs/                 # Agent 任务状态和中间产物
│   └── uploads/              # 上传文件
├── tests/                    # 测试用例
├── examples/                 # 示例小说
├── schemas/                  # JSON Schema
├── run_web.py                # Web 启动入口，自动检查 Vue 构建
├── 一键启动.bat              # Windows 一键启动脚本
├── pyproject.toml
└── README.md
```

---

## 输出剧本结构

```yaml
meta:
characters:
structure:
  acts:
    - chapters:
        - scenes:
            - beats:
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

历史测试覆盖：

```text
tests/test_models.py     - Beat / Character / Script 模型
tests/test_validator.py  - R01-R11 校验规则
tests/test_chapter.py    - 章节切分 / 中文数字 / 格式检测
tests/test_cleaner.py    - 文本清洗 / 对白提取
```

---

## 常见问题

### 打开后还是旧页面？

先确认访问的是：

```text
http://127.0.0.1:8765/
```

然后按 `Ctrl + F5` 强制刷新缓存。若仍然异常，重新构建前端：

```powershell
cd frontend
npm run build
```

### `/app` 刷新后页面没了？

当前后端已加入 Vue SPA fallback，`/app` 会返回 Vue 入口。如果仍异常，重启后端：

```powershell
python run_web.py
```

### 改了 Vue 但浏览器没变化？

双击 `一键启动.bat` 或运行 `python run_web.py`。启动脚本会检查前端源码时间戳，并在需要时自动重新构建。

---

## 实测效果

| 小说 | 规模 | 角色 | 场次 | 节拍 | 状态 |
|---|---:|---:|---:|---:|---|
| 《超新星纪元》(刘慈欣) | 27K 字 | 26 | 2 | 293 | Schema 校验通过 |
| 《龙族》(江南) | 40K 字 | 14 | 1 | 763 | Schema 校验通过 |

---

## 相关文档

| 文档 | 说明 |
|---|---|
| [Vue3升级计划.md](./Vue3升级计划.md) | Vue 3 前端升级思路 |
| [项目设计文档.md](./项目设计文档.md) | 当前项目设计说明 |
| [剧本YAML_Schema设计文档.md](./剧本YAML_Schema设计文档.md) | 剧本格式定义和字段设计 |
| [可行性分析报告.md](./可行性分析报告.md) | 技术和产品可行性分析 |

## 许可证

MIT

## 项目 DEMO 视频演示

【6月7日】 <https://www.bilibili.com/video/BV1WkE46PEnz/?share_source=copy_web&vd_source=fbebff46ad90de5fc5cdd6553cda8fbd>
