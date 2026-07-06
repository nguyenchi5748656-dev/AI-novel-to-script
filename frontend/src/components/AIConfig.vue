<template>
  <div class="card config-card">
    <div class="card-head">AI 配置</div>
    <div class="field">
      <label>提供商</label>
      <select v-model="convertStore.config.provider">
        <option value="deepseek">DeepSeek (推荐)</option>
        <option value="anthropic">Anthropic Claude</option>
        <option value="openai">OpenAI</option>
      </select>
    </div>
    <div class="field">
      <label>模型</label>
      <input v-model="convertStore.config.model" placeholder="deepseek-chat" />
    </div>
    <div class="field">
      <label>API Key</label>
      <input v-model="convertStore.config.apiKey" type="password" placeholder="留空从环境变量读取" />
    </div>
    <div class="field">
      <label>幕结构</label>
      <select v-model="convertStore.config.actStructure">
        <option value="三幕">三幕</option>
        <option value="四幕">四幕</option>
        <option value="五幕">五幕</option>
      </select>
    </div>
    <div class="field">
      <label>剧本标题</label>
      <input v-model="convertStore.config.title" placeholder="留空取文件名" />
    </div>
    <div class="field">
      <label>原著作者</label>
      <input v-model="convertStore.config.author" placeholder="未知作者" />
    </div>
  </div>
</template>

<script setup>
import { useConvertStore } from '@/stores/useConvertStore'
const convertStore = useConvertStore()
</script>
