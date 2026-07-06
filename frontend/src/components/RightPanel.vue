<template>
  <section class="main-panel">
    <TabNav />
    <ActionBar />

    <div class="result-panel">
      <div v-if="!hasContent" class="empty-state">
        <div class="agent-empty">
          <div class="agent-empty-head">
            <span class="agent-kicker">AGENT WORKBENCH</span>
            <h2>小说改编 Agent 工作台</h2>
            <p>上传小说后，Agent 会先规划任务，再按步骤分析、抽取角色、生成剧本、校验并输出 artifacts。</p>
          </div>
          <div class="agent-empty-grid">
            <div><span>01</span><b>Plan</b><small>生成执行计划与步骤</small></div>
            <div><span>02</span><b>Observe</b><small>实时查看进度和日志</small></div>
            <div><span>03</span><b>Artifacts</b><small>保存中间产物和校验报告</small></div>
            <div><span>04</span><b>Revise</b><small>提交修订意见或确认继续</small></div>
          </div>
        </div>
      </div>

      <div v-if="uiStore.activeTab === 'analyze' && novelStore.analysisData">
        <ChapterTable :data="novelStore.analysisData" />
      </div>

      <div v-if="uiStore.activeTab === 'convert'">
        <JobTimeline v-if="agentStore.jobId || agentStore.steps.length" />
        <div v-if="novelStore.hasResult">
          <ResultStats />
          <BeatChart />
          <CharacterGrid />
          <ValidationList />
          <div class="action-row" v-if="novelStore.yamlPath">
            <a
              class="btn-accent"
              :href="'/api/download?path=' + encodeURIComponent(novelStore.yamlPath)"
              download
            >下载 YAML 剧本</a>
          </div>
        </div>
      </div>

      <div v-if="uiStore.activeTab === 'validate' && novelStore.validationReport">
        <div class="result-banner" :class="novelStore.validationReport.is_valid ? 'banner-pass' : 'banner-fail'">
          {{ novelStore.validationReport.summary }}
        </div>
        <ValidationList />
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useUIStore } from '@/stores/useUIStore'
import { useNovelStore } from '@/stores/useNovelStore'
import { useAgentStore } from '@/stores/useAgentStore'
import TabNav from './TabNav.vue'
import ActionBar from './ActionBar.vue'
import ChapterTable from './ChapterTable.vue'
import ResultStats from './ResultStats.vue'
import BeatChart from './BeatChart.vue'
import CharacterGrid from './CharacterGrid.vue'
import ValidationList from './ValidationList.vue'
import JobTimeline from './JobTimeline.vue'

const uiStore = useUIStore()
const novelStore = useNovelStore()
const agentStore = useAgentStore()

const hasContent = computed(() =>
  novelStore.analysisData || novelStore.hasResult || agentStore.jobId || agentStore.steps.length
)
</script>
