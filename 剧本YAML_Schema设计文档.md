# 剧本 YAML Schema 设计文档

---

## 一、设计目标

本 Schema 旨在为 AI 辅助生成的剧本提供一个**结构化、人类可读、工具可解析**的中间格式。它需要在以下三者之间取得平衡：

| 维度 | 需求 |
|------|------|
| **人类编辑友好** | 编剧可以直接打开 YAML 文件修改对白、调整场次 |
| **AI 生成可靠** | 层级结构清晰、字段语义明确，AI 能稳定输出 |
| **格式可转换** | 可转换为 Final Draft(.fdx)、Fountain、PDF 等专业格式 |

---

## 二、Schema 层级总览

```
Script（剧本根节点）
├── meta                          # 元信息
│   ├── title                     # 剧本标题
│   ├── source_title              # 原著标题
│   ├── source_author             # 原著作者
│   ├── script_version            # 剧本版本号
│   ├── generated_by              # AI 生成信息
│   └── created_at                # 创建时间
│
├── characters                    # 角色表
│   └── [character]               # 单个角色
│       ├── id                    # 唯一标识符
│       ├── name                  # 正名
│       ├── aliases               # 别名列表
│       ├── description           # 角色描述
│       ├── archetype             # 角色原型
│       ├── gender                # 性别
│       ├── age_range             # 年龄段
│       ├── first_appearance      # 首次出场
│       └── relationships         # 关系列表
│
├── structure                     # 剧本结构
│   └── acts                      # 幕列表
│       └── [act]                 # 单幕
│           ├── act_number        # 幕序号
│           ├── act_title         # 幕标题（选填）
│           └── chapters          # 章节列表
│               └── [chapter]     # 单章
│                   ├── chapter_number   # 章序号
│                   ├── source_chapter   # 对应原著章节
│                   ├── chapter_title    # 章标题
│                   └── scenes           # 场列表
│                       └── [scene]      # 单场
│                           ├── scene_id        # 场标识符
│                           ├── heading         # 场标题（地点·时间）
│                           │   ├── location    # 地点
│                           │   ├── time        # 时间
│                           │   └── time_of_day # 时段
│                           ├── setting         # 场景描述
│                           ├── characters_present  # 出场角色
│                           ├── beats           # 节拍列表
│                           └── notes           # 编剧注释
│
└── notes                         # 全局注释
```

---

## 三、完整 YAML Schema 定义

### 3.1 根节点：Script

```yaml
# ============================================================
# Script — 剧本根节点
# ============================================================
meta:
  # [必填] 剧本标题
  title: "斗破苍穹·剧本版"
  
  # [必填] 原小说标题
  source_title: "斗破苍穹"
  
  # [必填] 原著作者
  source_author: "天蚕土豆"
  
  # [必填] 剧本版本，采用语义化版本号
  script_version: "0.1.0"
  
  # [必填] AI 生成信息
  generated_by:
    # 生成工具名称
    tool: "AI小说转剧本工具"
    # 工具版本
    tool_version: "1.0.0"
    # 使用的 AI 模型
    model: "claude-sonnet-4-6"
    # 生成时间 (ISO 8601)
    generated_at: "2026-06-05T14:30:00+08:00"
  
  # [选填] 剧本总页数估算（1页 ≈ 1分钟银幕时间）
  estimated_pages: 120
  
  # [选填] 剧本类型标签
  genre:
    - "玄幻"
    - "动作"
    - "冒险"
  
  # [选填] 剧本简介 / Logline
  logline: >
    天才少年萧炎在失去斗气后受尽冷眼，
    在药老的指导下重拾信心，踏上修炼之路，
    最终成为斗气大陆的巅峰强者。

# ============================================================
# characters — 角色表
# ============================================================
characters:
  # ---- 主角 ----
  - id: "char_001"
    name: "萧炎"
    aliases:
      - "炎儿"
      - "三少爷"
      - "萧家小子"
      - "岩枭"        # 化名
    description: >
      萧家三少爷，天资卓越却因神秘原因修为尽失。
      性格坚韧不拔、重情重义，在逆境中不断成长。
    archetype: "英雄"           # 角色原型（荣格原型或编剧经典原型）
    gender: "男"
    age_range: "15-20"         # 年龄段（故事跨度）
    first_appearance: "ch1_s1"  # 首次出场（scene_id）
    relationships:
      - target: "char_002"
        type: "师徒"
        description: "药老以灵魂状态寄居在萧炎戒指中，指导其修炼"
      - target: "char_003"
        type: "恋人"
        description: "青梅竹马，因萧炎修为尽失而产生隔阂"
  
  # ---- 导师角色 ----
  - id: "char_002"
    name: "药老"
    aliases:
      - "药尊者"
      - "老家伙"
    description: >
      曾经的斗气大陆顶级强者，遭暗算后只剩灵魂。
      寄居于戒指中，成为萧炎的导师。
    archetype: "导师"
    gender: "男"
    age_range: "外表60+，实际数百岁"
    first_appearance: "ch1_s3"
    relationships:
      - target: "char_001"
        type: "师徒"
        description: "收萧炎为徒，倾囊相授"

  # ---- 配角示例 ----
  - id: "char_003"
    name: "萧薰儿"
    aliases:
      - "薰儿"
      - "薰儿妹妹"
    description: >
      萧家养女，实为古族千金。在萧炎最落魄时对其不离不弃。
      天赋极高，容颜绝世。
    archetype: "爱人"
    gender: "女"
    age_range: "15-20"
    first_appearance: "ch1_s1"
    relationships:
      - target: "char_001"
        type: "恋人"
        description: "深爱萧炎，始终相信他会重新崛起"

# ============================================================
# structure — 剧本结构
# ============================================================
structure:
  acts:
    # ==================== 第一幕 ====================
    - act_number: 1
      act_title: "建置 — 天才的陨落"
      chapters:
        # ---- 第一章 ----
        - chapter_number: 1
          source_chapter: 1           # 对应原著第几章
          chapter_title: "陨落的天才"
          scenes:
            # --- 第一场 ---
            - scene_id: "ch1_s1"
              heading:
                location: "萧家演武场"
                # 场景类型枚举
                location_type: "ext"   # ext(外景) | int(内景) | ext/int
                time: "清晨"
                time_of_day: "morning" # dawn | morning | noon | afternoon | evening | night | midnight
                # 可选：时间标注方式也可以是模糊时间
                # time_label: "三年前"
              
              # [必填] 场景环境描写
              setting: |
                晨雾还未散尽，萧家演武场上的青石板泛着湿润的光泽。
                场边立着七根测试斗气等级的黑石碑，最高的一根足有三丈。
                数百名萧家子弟围在演武场四周，窃窃私语。
              
              # [必填] 本场出场的角色 ID 列表
              characters_present:
                - "char_001"     # 萧炎
                - "char_003"     # 萧薰儿
              
              # [必填] 节拍序列 —— 剧本的最小叙事单元
              beats:
                # ---------- Beat 1 ----------
                - type: "narration"     # narration, dialogue, action, transition
                  content: >
                    萧炎站在演武场中央，所有人的目光都聚焦在他身上。
                    他深吸一口气，将手掌按在黑石碑上。

                # ---------- Beat 2 ----------
                - type: "action"
                  character: "char_001"     # 动作的执行者
                  content: >
                    萧炎闭上双眼，体内斗气缓缓流向掌心。他的眉头紧锁，
                    额头上渗出细密的汗珠。黑石碑上的光芒闪烁了一下，
                    随即黯淡下去——斗之力，三段。

                # ---------- Beat 3 ----------
                - type: "narration"
                  content: >
                    人群中爆发出一阵压抑不住的哄笑。
                    "三段？三年前他可是达到了七段的天才！"

                # ---------- Beat 4 ----------
                - type: "dialogue"
                  character: "char_001"
                  content: "（低声自语）怎么可能……又退步了……"
                  # [选填] 括号说明 —— 表演指导
                  parenthetical: "声音沙哑，满是不甘"
                  # [选填] 对白的情感基调
                  emotion: "绝望"
                  # [选填] 对白时角色的动作（与对白同时发生）
                  simultaneous_action: "双手紧握成拳，指甲深深嵌入掌心"

                # ---------- Beat 5 ----------
                - type: "action"
                  character: "char_003"
                  content: >
                    人群中，萧薰儿静静看着演武场中央的萧炎。
                    她的眼神里没有嘲笑，只有深深的担忧。

                # ---------- Beat 6 ----------
                - type: "transition"
                  content: "切至萧炎内心回忆"
                  # 转场效果（可选，供导演参考）
                  transition_type: "dissolve"  # cut | dissolve | fade_in | fade_out | wipe

              # [选填] 编剧对本场的注释
              notes:
                - type: "reminder"
                  content: "此处的演武场氛围需要营造强烈的对比——三年前的辉煌 vs 现在的落魄"

            # --- 第二场 ---
            - scene_id: "ch1_s2"
              heading:
                location: "萧炎房间"
                location_type: "int"
                time: "深夜"
                time_of_day: "night"
              setting: |
                月光从窗外洒入，照在萧炎苍白的面容上。
                房间里弥漫着药草的苦味。
              characters_present:
                - "char_001"
                - "char_002"
              beats:
                - type: "action"
                  character: "char_001"
                  content: >
                    萧炎盘膝坐在床上，手指无意识地摩挲着母亲留下的戒指。
                    他的眼神空洞，盯着墙壁上一道道记录修炼进度的刻痕。
                
                - type: "dialogue"
                  character: "char_001"
                  content: "三年了……斗气不增反降。娘，我该怎么办？"
                  parenthetical: "声音低沉，几不可闻"
                  emotion: "迷茫"

                - type: "action"
                  character: null      # 无特定角色，属于环境/道具动作
                  content: >
                    戒指表面突然泛起微弱的光芒，一缕青烟从戒面飘出，
                    缓缓凝聚成一个虚幻的老者身影。

                - type: "dialogue"
                  character: "char_002"
                  content: "小子，你手上的戒指……倒是有趣。"
                  parenthetical: "声音飘渺，带着一丝玩味"
                  emotion: "好奇"

                - type: "action"
                  character: "char_001"
                  content: >
                    萧炎猛地睁开眼睛，翻身下床。他警惕地盯着
                    眼前半透明的老者身影，右手下意识摸向腰间的短刀。

                - type: "dialogue"
                  character: "char_001"
                  content: "你是谁？！"
                  parenthetical: "警惕"
                  emotion: "震惊"

              notes:
                - type: "suggestion"
                  content: "戒指发光到药老出场的过程可以加特效标注——青色光效，半透明质感"

    # ==================== 第二幕 ====================
    - act_number: 2
      act_title: "对抗 — 重回巅峰之路"
      chapters: []

    # ==================== 第三幕 ====================
    - act_number: 3
      act_title: "解决 — 斗气大陆的巅峰"
      chapters: []

# ============================================================
# notes — 全局编剧注释
# ============================================================
notes:
  - type: "adaptation_note"
    content: >
      原著中大量内心独白已转换为动作描写或角色表情，
      以便在银幕上视觉化呈现。部分重复的战斗场面已做合并处理。
      # FIXME: 第三章的炼丹场景细节需要进一步打磨。
```

---

## 四、字段详解与设计原因

### 4.1 `meta` — 元信息

| 字段 | 类型 | 必填 | 设计原因 |
|------|------|------|----------|
| `title` | string | ✅ | 剧本独立标题，可能与原著不同 |
| `source_title` | string | ✅ | 保留原著的版权追溯信息 |
| `source_author` | string | ✅ | 版权归属，对 IP 改编至关重要 |
| `script_version` | string | ✅ | 支持多轮 AI 迭代生成，版本追踪 |
| `generated_by` | object | ✅ | 记录生成工具和模型，方便回溯和调试 |
| `estimated_pages` | int | ❌ | 好莱坞标准：1 页剧本 ≈ 1 分钟银幕时间 |
| `genre` | array | ❌ | 方便剧本分类和检索 |
| `logline` | string | ❌ | 一句话梗概，是剧本的"名片" |

**核心设计原因**：元信息模块是为了确保剧本的**可追溯性**。在 AI 辅助创作场景下，同一部小说可能被多次转换（调整 Prompt、切换模型、人工修改后重新生成），版本号和时间戳让整个创作过程有据可查。`generated_by` 记录了 AI 模型信息，当模型升级后可以对比不同版本的转换质量。

### 4.2 `characters` — 角色表

**设计原因**：角色表是全局引用源，所有 Beat 中的 `character` 字段引用此处的 `id`。这种设计解决了几个关键问题：

1. **别名统一**：小说中同一角色常有多个称呼（本名、绰号、敬称、化名），`aliases` 列表让 AI 和读者都能明确指代关系
2. **引用完整性**：通过 `character.id` 引用可以校验剧本中提到的角色是否都在角色表中定义
3. **首次出场追踪**：`first_appearance` 帮助编剧快速定位角色引入点
4. **关系图谱**：`relationships` 内嵌在角色定义中，构建角色关系网，方便后续做角色弧光分析

**为什么 `relationships` 嵌入角色而不是独立？**
- 减少 YAML 层级深度，编辑一个角色时可以直观看到其所有关系
- 关系数据的自然归属：以角色为中心组织信息符合人类思维习惯
- 虽然存在数据冗余（A 与 B 的关系在两边各写一次），但这种冗余让编辑更方便——打开任一角色的定义都能看到完整关系

### 4.3 `structure.acts.chapters.scenes` — 三层嵌套结构

**设计原因**：采用 `幕 → 章 → 场` 的三层嵌套，而非扁平化场景列表：

| 考量 | 三层嵌套 | 扁平化 |
|------|---------|--------|
| AI 理解难度 | ✅ 与小说结构天然对应 | ❌ 丢失层级语义 |
| 人类编辑 | ✅ 折叠/展开，按章节导航 | ❌ 需靠命名约定组织 |
| 输出顺序控制 | ✅ 结构即顺序 | ⚠️ 需额外排序字段 |
| YAML 缩进深度 | ⚠️ 最深 8 级缩进 | ✅ 较浅 |

**为什么不使用四层（加"序列"层）或五层（加"段落"层）？**
- 电视剧剧本可能需要四层（季 → 集 → 幕 → 场），但当前 Schema 定位为电影/短剧剧本
- "场"以下用 `beats` 数组而非再嵌套"段落"层，因为场景内的叙事单元（节拍）是线性序列而非树形结构

### 4.4 `scene.heading` — 场标题

**设计原因**：遵循好莱坞剧本格式规范中的 **Master Scene Heading（主场景标题）**：

```
[内景/外景].[地点] - [时间]
INT. 萧炎房间 - 夜
EXT. 演武场 - 清晨
```

这是全球编剧软件的通用格式（Final Draft、Celtx、Fade In 均支持），确保本工具输出的剧本可与专业生态对接。

`location_type` 和 `time_of_day` 的枚举值设计为可控词汇，避免 AI 生成"大概在花园里"这种模糊描述。

### 4.5 `scene.beats` — 节拍（Beat）

**这是整个 Schema 最核心的设计决策。**

#### 为什么引入 Beat 概念？

小说是**叙述体**，剧本是**表演体**。转换的核心不是"格式改写"，而是**叙事视角的切换**——从叙述者的全知视角切换到摄影机的客观视角。

Beat 是这一转换的基本单位：
- 一段小说叙述可能包含多个 Beat（先是环境描写 → 角色动作 → 角色说话）
- 一个 Beat 是剧本中最小的、不可再分的叙事单元
- 所有 Beat 合起来就是完整的剧本演出脚本

#### Beat 类型枚举

| 类型 | 含义 | `character` 字段 | 设计原因 |
|------|------|------------------|----------|
| `narration` | 环境描写/叙述旁白 | ❌ 可选 | 对应小说中非角色视角的描写段落 |
| `action` | 角色动作 | ✅ 必填 | 剧本的核心——"展示而非讲述" |
| `dialogue` | 角色对白 | ✅ 必填 | 与 action 明确分离，方便对白统计和导出 |
| `transition` | 转场/蒙太奇 | ❌ 可选 | 电影语法的特有元素，小说中只有模糊对应 |

**为什么不用 `voice_over`（画外音）和 `off_screen`（画外音）？**
- 这两个是技术性更强的电影术语，第一版 Schema 将它们作为 `dialogue` 的 `parenthetical` 标注处理（如标注 "V.O." 或 "O.S."），保持 Schema 简洁
- 后续版本可以在 `beat` 下增加 `delivery` 枚举字段

#### `simultaneous_action` 的设计

在剧本中，角色经常边说话边做动作：

```
萧炎
（擦去嘴角的血迹）
这就是你的全部实力吗？
```

传统编剧软件用括号说明实现，但括号说明（`parenthetical`）和同时动作（`simultaneous_action`）在语义上有区别：
- **parenthetical**：语气、情绪、"对谁说话"——帮助演员理解台词
- **simultaneous_action**：与台词同时发生的肢体动作——帮助导演和分镜理解画面

分开存储可以让后续的**分镜脚本自动生成**或**动画预演**功能分别利用这两类信息。

### 4.6 `beats[].emotion` — 情感标注

**设计原因**：这是一个前瞻性设计。当前版本的情感标注主要用于：
1. 辅助编剧理解角色情感弧线
2. 为后续**角色情感曲线可视化**功能提供数据
3. 专业配音/动画制作时可以筛选特定情绪的对白

情感值使用中文标签（"愤怒"、"悲伤"、"喜悦"），而非英文或数字编码，原因是目标用户是中文编剧，中文标签更直观。

### 4.7 `notes` — 编剧注释系统

**设计原因**：AI 生成的剧本不完美，`notes` 机制让 AI 可以标记：

| 注释类型 | 含义 | 示例 |
|----------|------|------|
| `reminder` | 提醒编剧注意 | "此处的情绪转折需要强化" |
| `suggestion` | AI 的改编建议 | "建议将这段内心独白改为闪回" |
| `question` | AI 不确定的地方 | "此处说话人可能是张三或李四" |
| `adaptation_note` | 改编决策说明 | "原文 5000 字战斗已压缩为蒙太奇" |
| `fixme` | 标记已知问题 | "第三章的炼丹场景需要细化" |

这不仅提高了剧本的可用性，也为 AI 的后续迭代提供了明确的改进方向——下一轮转换可以针对 `# FIXME` 标记的段落重点优化。

---

## 五、与标准剧本格式的映射关系

本 Schema 可无损转换为以下行业标准格式：

| 目标格式 | 转换难度 | 说明 |
|----------|----------|------|
| **Fountain** (.fountain) | 🟢 低 | 纯文本标记语言，YAML → Fountain 是模板替换 |
| **Final Draft** (.fdx) | 🟡 中 | XML 格式，需要 XML 序列化 |
| **PDF 剧本** | 🟡 中 | 需排版引擎（如 ReportLab），保留标准剧本格式 |
| **CSV/表格** | 🟢 低 | 按场次展开为行，便于制片统筹 |

**Fountain 格式示例**（自动生成的目标）：

```fountain
INT. 萧炎房间 - 夜

月光洒入房间。

萧炎盘膝坐在床上，摩挲着母亲留下的戒指。

萧炎
（声音低沉，几不可闻）
三年了……斗气不增反降。娘，我该怎么办？

戒指泛起光芒，一缕青烟凝聚成虚幻的老者身影。

药老
（飘渺，带着一丝玩味）
小子，你手上的戒指……倒是有趣。
```

---

## 六、Schema 扩展性设计

### 6.1 向后兼容原则

- 新增字段一律设为**选填**（`required: false`）
- 枚举值只能**增加**，不能删除
- 字段语义不能**改变**（可以细化，不能反转）

### 6.2 预留扩展点

| 扩展点 | 当前状态 | 未来方向 |
|--------|----------|----------|
| `beat.delivery` | 不存在 | V.O.(画外音)、O.S.(画外)、P.A.(公共广播) |
| `scene.shot_list` | 不存在 | 分镜脚本（景别、机位、运动） |
| `character.arc` | 不存在 | 角色弧光追踪 |
| `act.story_beat` | 不存在 | Blake Snyder 节拍表（15 个故事节拍） |
| `scene.budget_estimate` | 不存在 | 制片成本估算（特效量、群演人数） |

### 6.3 版本兼容策略

Schema 版本号遵循 `MAJOR.MINOR.PATCH`：
- **MAJOR**：删除字段、改变语义 — 需要迁移工具
- **MINOR**：新增必填字段 — 旧文件无法通过校验
- **PATCH**：新增选填字段、文档变更 — 完全向后兼容

---

## 七、Schema 验证规则

除了结构正确外，以下**语义规则**应在处理流水线中验证：

| 规则编号 | 规则描述 | 严重级别 |
|----------|----------|----------|
| R01 | `characters_present` 中的 ID 必须在 `characters` 表中定义 | ERROR |
| R02 | `beat.character` 引用的 ID 必须在 `characters` 表中定义 | ERROR |
| R03 | `character.first_appearance` 引用的 `scene_id` 必须存在 | WARNING |
| R04 | 两个连续 Beat 不能有完全相同的内容 | WARNING |
| R05 | `dialogue` 类型的 Beat 必须有 `character` 字段 | ERROR |
| R06 | `action` 类型的 Beat 必须有 `character` 字段 | ERROR |
| R07 | `scene_id` 必须全局唯一 | ERROR |
| R08 | 对话 Beat 的 `content` 不应以引号包裹（YAML 中直接写纯文本） | WARNING |
| R09 | `setting` 不应为空或少于 10 个字符 | WARNING |
| R10 | `characters_present` 不应为空（至少有一个角色或群演标注） | WARNING |

---

## 八、总结

本 YAML Schema 的设计核心思想是：

1. **以编剧为中心**：字段命名、注释体系、层级折叠都服务于人类编辑者
2. **结构即规范**：三幕→章→场→节拍的层级映射了叙事结构，而非仅仅是数据容器
3. **渐进式细化**：核心字段保证 AI 稳定输出，扩展字段支持专业级打磨
4. **生态兼容**：可转换为 Fountain、Final Draft 等专业格式，不制造格式孤岛

这个 Schema 在 **AI 生成可靠性** 和 **人类编辑灵活性** 之间找到了平衡点——既不会因为过于复杂导致 AI 输出失败，也不会因为过于简陋而丧失专业剧本的结构化表达能力。
