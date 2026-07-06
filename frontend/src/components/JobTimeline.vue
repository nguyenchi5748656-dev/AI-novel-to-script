<template>
  <div class="timeline">
    <div class="timeline-header">
      <div>
        <span>Agent 工作流</span>
        <small v-if="agentStore.jobId">任务 ID: {{ agentStore.jobId }}</small>
      </div>
      <span class="pass" v-if="agentStore.isCompleted">已完成</span>
      <span class="fail" v-else-if="agentStore.isFailed">失败</span>
      <span class="running-label" v-else-if="agentStore.isRunning">运行中</span>
    </div>

    <div class="progress-bar">
      <div class="progress-fill" :style="{ width: agentStore.progress + '%' }" />
    </div>
    <div class="progress-text">{{ agentStore.progress }}% · {{ agentStore.message || '等待 Agent 输出当前动作' }}</div>

    <div class="step-list">
      <div
        v-for="step in agentStore.steps"
        :key="step.id"
        class="step"
        :class="step.status"
      >
        <div class="step-dot">
          <span v-if="step.status === 'completed'">&#10003;</span>
          <span v-else-if="step.status === 'running'" class="spinner" />
          <span v-else>&#9679;</span>
        </div>
        <div class="step-body">
          <div class="step-title">{{ step.title }}</div>
          <div class="step-desc" v-if="step.description">{{ step.description }}</div>
        </div>
      </div>
    </div>

    <div class="artifact-list" v-if="agentStore.artifacts.length">
      <h3>Artifacts</h3>
      <div class="artifact-chip" v-for="artifact in agentStore.artifacts" :key="artifact">
        {{ artifact }}
      </div>
    </div>

    <div class="timeline-logs" v-if="agentStore.events.length">
      <h3>实时日志</h3>
      <div class="log-item" v-for="(evt, i) in agentStore.events.slice(-12)" :key="i">
        <span class="log-time">{{ evt.stage }}</span>
        {{ evt.message }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { useAgentStore } from '@/stores/useAgentStore'

const agentStore = useAgentStore()
</script>
