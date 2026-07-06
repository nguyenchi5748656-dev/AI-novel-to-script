# Vue 3 前端升级计划

> 从纯 HTML/CSS/vanilla JS → Vue 3 + Vite + Pinia 单页应用  
> 预计工期：6 个工作日  
> 目标：不修改任何后端代码，仅替换 `src/web/` 前端层

---

## 总览

```
Day 1:   脚手架搭建 + 路由 + 基础布局组件
Day 2:   Splash 首页 + 顶部导航 + 双栏框架迁移
Day 3:   左侧栏组件（文件上传/统计/AI配置）+ 分析功能
Day 4:   右侧栏组件（转换/校验/结果展示）+ Pinia 状态管理
Day 5:   Agent 进度时间线 + SSE 实时推送 + YAML 编辑器
Day 6:   动画完善 + 主题切换 + 图表 + 测试 + 打包
```

---

## Day 1：脚手架 + 路由 + 布局

### 步骤 1.1：创建 Vue 3 项目

```bash
# 在项目根目录下创建 frontend 子目录
npm create vite@latest frontend -- --template vue
cd frontend
npm install
npm install vue-router pinia @vueuse/core
npm install gsap
npm install -D @vitejs/plugin-vue
```

### 步骤 1.2：配置 Vite 代理

`vite.config.js` — 开发时把 `/api` 请求代理到 FastAPI 后端：

```js
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8765',
      '/static': 'http://127.0.0.1:8765',
    }
  }
})
```

### 步骤 1.3：建立路由

`src/router/index.js` — 两个路由：

| 路径 | 组件 | 说明 |
|------|------|------|
| `/` | `SplashScreen.vue` | 首页全屏动画 |
| `/app` | `AppLayout.vue` | 操作页（双栏布局） |

```js
const routes = [
  { path: '/', name: 'splash', component: () => import('@/views/SplashScreen.vue') },
  { path: '/app', name: 'app', component: () => import('@/views/AppLayout.vue') },
]
```

### 步骤 1.4：搭建 AppLayout 骨架

`AppLayout.vue` 就是现在的左右分栏结构，但不写具体内容：

```html
<template>
  <TopBar @go-home="router.push('/')" />
  <div class="main-layout">
    <SidePanel />     <!-- 占位 -->
    <RightPanel />     <!-- 占位 -->
  </div>
</template>
```

**交付物**: `npm run dev` 能在浏览器看到首页 → 点击进入 → 双栏空白框架。

---

## Day 2：Splash 首页 + 双栏框架内容

### 步骤 2.1：Splash 首页组件

`SplashScreen.vue` — 迁移现有的 splash 层：

```html
<template>
  <div class="splash" @click="enter">
    <div :class="['splash-content', { 'splash-exit': exiting }]">
      <h1 class="splash-title">AI 小说转剧本工具</h1>
      <p class="splash-sub">上传小说 · 一键生成结构化 YAML 剧本</p>
      <p class="splash-hint">轻触任意位置进入</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const exiting = ref(false)

function enter() {
  exiting.value = true
  setTimeout(() => router.push('/app'), 700)
}
</script>
```

### 步骤 2.2：TopBar 组件

`TopBar.vue` — 迁移顶栏：

```html
<template>
  <header class="topbar">
    <div class="topbar-inner">
      <h1 class="logo" @click="$emit('goHome')">AI 小说转剧本</h1>
      <span class="topbar-ver">v0.2</span>
    </div>
  </header>
</template>
```

### 步骤 2.3：TabNav 组件

`TabNav.vue` — 三个标签切换，用 Pinia 管理当前标签：

```js
// stores/useUIStore.js
export const useUIStore = defineStore('ui', () => {
  const activeTab = ref('analyze')
  function switchTab(name) { activeTab.value = name }
  return { activeTab, switchTab }
})
```

**交付物**: 首页动画正常 → 点击进入操作页 → 顶栏 + 标签切换可用。

---

## Day 3：左侧栏组件

### 步骤 3.1：FileUpload 组件

`FileUpload.vue` — 文件拖拽上传，用 Vue 的 `ref` 管理文件对象：

```html
<template>
  <div
    class="upload-zone"
    :class="{ 'drag-over': isDragging }"
    @click="triggerInput"
    @dragover.prevent="isDragging = true"
    @dragleave="isDragging = false"
    @drop.prevent="handleDrop"
  >
    <input ref="fileInput" type="file" accept=".txt,.md" @change="handleFile" hidden />
    <div class="zone-inner">
      <div class="zone-icon">+</div>
      <div>{{ fileName || '点击或拖拽上传小说' }}</div>
      <div class="zone-hint">支持 .txt / .md</div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useNovelStore } from '@/stores/useNovelStore'

const novelStore = useNovelStore()
const fileInput = ref(null)
const fileName = ref('')
const isDragging = ref(false)

function triggerInput() { fileInput.value?.click() }

async function handleFile(e) {
  const file = e.target.files[0]
  if (!file) return
  fileName.value = file.name
  novelStore.setFile(file)
  // 自动触分析
  await novelStore.analyze()
}

function handleDrop(e) {
  isDragging.value = false
  fileInput.value.files = e.dataTransfer.files
  handleFile({ target: { files: e.dataTransfer.files } })
}
</script>
```

### 步骤 3.2：FileStats 组件

`FileStats.vue` — 响应式统计卡片：

```html
<template>
  <div class="card" v-if="novelStore.analysisData">
    <div class="card-head">文件统计</div>
    <div class="mini-stats">
      <StatItem label="总字符" :value="novelStore.analysisData.char_count" />
      <StatItem label="Token" :value="novelStore.analysisData.token_estimate" />
      <StatItem label="章数" :value="novelStore.analysisData.total_chapters" />
      <StatItem label="对白" :value="novelStore.analysisData.dialogue_count" />
    </div>
    <InfoRow label="章节格式" :value="novelStore.analysisData.detected_format" />
    <InfoRow label="处理策略" :value="novelStore.analysisData.strategy" />
  </div>
</template>
```

### 步骤 3.3：AIConfig 组件

`AIConfig.vue` — 用 `v-model` 双向绑定配置：

```html
<template>
  <div class="card">
    <div class="card-head">AI 配置</div>
    <div class="field">
      <label>提供商</label>
      <select v-model="config.provider">
        <option value="deepseek">DeepSeek</option>
        <option value="anthropic">Anthropic Claude</option>
        <option value="openai">OpenAI</option>
      </select>
    </div>
    <div class="field">
      <label>模型</label>
      <input v-model="config.model" placeholder="deepseek-chat" />
    </div>
    <!-- ... 更多字段 ... -->
  </div>
</template>
```

**交付物**: 上传文件 → 自动分析 → 左侧卡片实时显示统计数据。

---

## Day 4：右侧栏组件 + 状态管理

### 步骤 4.1：Pinia Store 设计

```
stores/
├── useNovelStore.js     # 文件 + 分析结果 + 角色 + 剧本
├── useConvertStore.js   # AI 配置 + 转换状态
├── useAgentStore.js     # Job 进度 + SSE 连接
└── useUIStore.js        # 主题 + Tab + 侧栏折叠
```

`useNovelStore.js` 骨架：

```js
export const useNovelStore = defineStore('novel', () => {
  const file = ref(null)
  const analysisData = ref(null)
  const scriptResult = ref(null)   // 转换结果
  const validationReport = ref(null)

  async function analyze() {
    const fd = new FormData(); fd.append('file', file.value)
    const res = await fetch('/api/analyze', { method: 'POST', body: fd })
    analysisData.value = await res.json()
  }

  async function convert(config) {
    const fd = new FormData(); fd.append('file', file.value)
    // ... 加配置参数
    const res = await fetch('/api/jobs', { method: 'POST', body: fd })
    // 返回 job_id，切换到 SSE 监听
    return await res.json()
  }

  return { file, analysisData, scriptResult, validationReport, analyze, convert }
})
```

### 步骤 4.2：ResultStats 组件

`ResultStats.vue` — 接收 `scriptResult` prop，渲染统计卡片行：

```
角色: 26    幕数: 2    场次: 2    节拍: 293
```

### 步骤 4.3：BeatChart 组件

`BeatChart.vue` — 用纯 CSS + Vue 渲染节拍分布条（不引入 ECharts 先）：

```html
<template>
  <div class="beat-bars">
    <div v-for="(count, type) in distribution" :key="type" class="beat-bar">
      <span class="beat-label">{{ type }}</span>
      <div class="bar">
        <div class="fill" :style="{ width: (count / max * 100) + '%', background: colors[type] }"></div>
      </div>
      <span class="beat-count">{{ count }}</span>
    </div>
  </div>
</template>
```

### 步骤 4.4：ValidationList 组件

`ValidationList.vue` — 错误/警告列表，用 `<TransitionGroup>` 做入场动画：

```html
<TransitionGroup name="list" tag="div">
  <div v-for="(err, i) in errors" :key="i" class="issue error">
    [ERROR] {{ err.rule }}: {{ err.message }}
    <small>{{ err.location }}</small>
  </div>
</TransitionGroup>
```

**交付物**: 上传 → 配置 → 点击转换 → 右侧展示统计 + 节拍分布 + 校验报告。

---

## Day 5：Agent 进度 + SSE + YAML 编辑器

### 步骤 5.1：useAgentStore — SSE 集成

```js
export const useAgentStore = defineStore('agent', () => {
  const jobId = ref(null)
  const plan = ref(null)
  const steps = ref([])
  const progress = ref(0)
  const message = ref('')
  const events = ref([])
  let eventSource = null

  async function startJob(file, config) {
    const fd = new FormData(); fd.append('file', file)
    // ... 加 config
    const res = await fetch('/api/jobs', { method: 'POST', body: fd })
    const data = await res.json()
    jobId.value = data.job_id
    plan.value = data.plan
    steps.value = data.plan.steps
    connectSSE(data.job_id)
  }

  function connectSSE(id) {
    eventSource = new EventSource(`/api/jobs/${id}/events`)
    eventSource.onmessage = (e) => {
      const evt = JSON.parse(e.data)
      events.value.push(evt)
      progress.value = evt.progress
      message.value = evt.message
      // 更新对应步骤状态
      const step = steps.value.find(s => s.id === evt.stage)
      if (step) { step.status = 'completed'; step.progress = evt.progress }
    }
  }

  function disconnect() { eventSource?.close() }

  return { jobId, plan, steps, progress, message, events, startJob, disconnect }
})
```

### 步骤 5.2：JobTimeline 组件

`JobTimeline.vue` — 实时进度时间线：

```html
<template>
  <div class="timeline">
    <div v-for="step in agentStore.steps" :key="step.id" class="step" :class="step.status">
      <div class="step-dot">
        <span v-if="step.status === 'completed'">✓</span>
        <span v-else-if="step.status === 'running'" class="spinner" />
      </div>
      <div class="step-body">
        <div class="step-title">{{ step.title }}</div>
        <div class="step-desc">{{ step.description }}</div>
      </div>
    </div>
    <div class="progress-bar">
      <div class="progress-fill" :style="{ width: agentStore.progress + '%' }" />
    </div>
  </div>
</template>
```

### 步骤 5.3：YamlPreview 组件

`YamlPreview.vue` — 基础的 YAML 语法高亮（用 `<pre>` + 正则着色）：

```html
<template>
  <div class="yaml-preview">
    <div class="toolbar">
      <button @click="download">下载</button>
      <button @click="copy">复制</button>
    </div>
    <pre class="yaml-content" v-html="highlightedYaml" />
  </div>
</template>
```

> 后续可替换为 CodeMirror 6 实现真正的编辑器。

**交付物**: 点击转换 → 进度时间线实时更新 → 完成后展示结果 + YAML 预览 + 下载。

---

## Day 6：动画 + 主题 + 打包

### 步骤 6.1：GSAP 动画集成

用 GSAP 增强关键动画：

| 场景 | GSAP 实现 |
|------|------|
| Splash 粒子画布 | `gsap.to()` 驱动 canvas 粒子 |
| 页面切换 | `gsap.timeline()` 编排多步动画 |
| 统计数据 | 数字从 0 递增到目标值 `{ value: 293 }` |
| 进度条 | `gsap.to('.progress-fill', { width: '65%', duration: 0.5 })` |

### 步骤 6.2：暗色/亮色主题切换

用 VueUse 的 `useDark` + `useToggle`：

```js
import { useDark, useToggle } from '@vueuse/core'
const isDark = useDark()
const toggleDark = useToggle(isDark)
```

CSS 变量控制全站颜色，一键切换。当前默认暗色主题不变。

### 步骤 6.3：Vite 打包

```bash
npm run build
# 输出到 frontend/dist/
```

配置 FastAPI 在生产环境 serve 这个目录：

```python
# server.py 修改
app.mount("/", StaticFiles(directory="frontend/dist", html=True))
```

### 步骤 6.4：更新启动脚本

```bash
# run_web.py 或 一键启动.bat 增加：
cd frontend && npm run build && cd ..
# 然后启动 uvicorn
```

**交付物**: `npm run build` 生成优化后的静态文件，FastAPI 直接 serve。

---

## 文件变更清单

```
新增:
frontend/
├── index.html                    # Vite 入口
├── vite.config.js                # 代理配置
├── package.json
├── src/
│   ├── main.js                   # createApp + router + pinia
│   ├── App.vue                   # 根组件 (<RouterView />)
│   ├── router/index.js           # 两个路由
│   ├── stores/
│   │   ├── useNovelStore.js
│   │   ├── useConvertStore.js
│   │   ├── useAgentStore.js
│   │   └── useUIStore.js
│   ├── views/
│   │   ├── SplashScreen.vue
│   │   └── AppLayout.vue
│   └── components/
│       ├── TopBar.vue
│       ├── SidePanel.vue
│       ├── RightPanel.vue
│       ├── TabNav.vue
│       ├── FileUpload.vue
│       ├── FileStats.vue
│       ├── AIConfig.vue
│       ├── ResultStats.vue
│       ├── BeatChart.vue
│       ├── CharacterGrid.vue
│       ├── ValidationList.vue
│       ├── JobTimeline.vue
│       ├── YamlPreview.vue
│       └── StatItem.vue
├── assets/
│   └── style.css                # 迁移后的样式

修改:
run_web.py                       # 增加 npm build 步骤（可选）
src/web/server.py                # 生产环境 serve dist/ 目录
```

---

## 零风险策略

升级过程遵循两个原则：

1. **后端零修改**: 所有 API 端点不变，Vue 前端通过 `fetch()` 调同样的接口
2. **逐步替换**: 旧 `index.html` 保留不动，新前端放在独立 `frontend/` 目录并行开发，开发期间访问 `localhost:5173`（Vite dev server），后端仍跑在 `localhost:8765`，Vite 自动代理 API 请求
