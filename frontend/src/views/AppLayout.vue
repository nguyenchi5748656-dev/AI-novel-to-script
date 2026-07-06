<template>
  <div class="app-page">
    <div class="splash-bg-glow"></div>
    <BgParticles />
    <div class="ambient-line line-a"></div>
    <div class="ambient-line line-b"></div>
    <TopBar @go-home="router.push('/')" />

    <div class="main-container">
      <div class="main-layout">
        <SidePanel />
        <RightPanel />
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import TopBar from '@/components/TopBar.vue'
import SidePanel from '@/components/SidePanel.vue'
import RightPanel from '@/components/RightPanel.vue'
import BgParticles from '@/components/BgParticles.vue'

const router = useRouter()
</script>
