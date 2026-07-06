<template>
  <div class="splash" @click="enter">
    <canvas ref="canvas" class="splash-canvas" />
    <div class="light-beam beam-a"></div>
    <div class="light-beam beam-b"></div>
    <div :class="['splash-content', { 'splash-exit': exiting }]">
      <h1 class="splash-title">AI 小说转剧本工具</h1>
      <p class="splash-sub">上传小说 · 一键生成结构化 YAML 剧本</p>
      <p class="splash-hint">轻触任意位置进入</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { gsap } from 'gsap'

const router = useRouter()
const exiting = ref(false)
const canvas = ref(null)
let ctx, particles = [], animId

function initCanvas() {
  const c = canvas.value
  if (!c) return
  c.width = window.innerWidth
  c.height = window.innerHeight
  ctx = c.getContext('2d')
  particles = Array.from({ length: 80 }, () => ({
    x: Math.random() * c.width,
    y: Math.random() * c.height,
    r: Math.random() * 1.5 + 0.5,
    vx: (Math.random() - 0.5) * 0.4,
    vy: (Math.random() - 0.5) * 0.4,
    alpha: Math.random() * 0.5 + 0.2
  }))
}

function animate() {
  const c = canvas.value
  if (!ctx || !c) return
  ctx.clearRect(0, 0, c.width, c.height)

  // 连线
  for (let i = 0; i < particles.length; i++) {
    for (let j = i + 1; j < particles.length; j++) {
      const dx = particles[i].x - particles[j].x
      const dy = particles[i].y - particles[j].y
      const dist = Math.sqrt(dx * dx + dy * dy)
      if (dist < 120) {
        ctx.strokeStyle = `rgba(129,140,248,${0.08 * (1 - dist / 120)})`
        ctx.lineWidth = 0.5
        ctx.beginPath()
        ctx.moveTo(particles[i].x, particles[i].y)
        ctx.lineTo(particles[j].x, particles[j].y)
        ctx.stroke()
      }
    }
  }

  // 粒子
  for (const p of particles) {
    ctx.fillStyle = `rgba(192,132,252,${p.alpha})`
    ctx.beginPath()
    ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2)
    ctx.fill()
    p.x += p.vx
    p.y += p.vy
    if (p.x < 0 || p.x > c.width) p.vx *= -1
    if (p.y < 0 || p.y > c.height) p.vy *= -1
  }

  animId = requestAnimationFrame(animate)
}

function enter() {
  if (exiting.value) return
  exiting.value = true
  // 粒子消散
  if (canvas.value) {
    gsap.to(canvas.value, { opacity: 0, duration: 0.5, ease: 'power2.in' })
  }
  setTimeout(() => router.push('/app'), 700)
}

function onResize() {
  if (canvas.value) {
    canvas.value.width = window.innerWidth
    canvas.value.height = window.innerHeight
  }
}

onMounted(() => {
  initCanvas()
  animate()
  window.addEventListener('resize', onResize)
})
onUnmounted(() => {
  cancelAnimationFrame(animId)
  window.removeEventListener('resize', onResize)
})
</script>

<style scoped>
.splash-canvas {
  position: absolute; inset: 0;
  width: 100%; height: 100%;
  pointer-events: none;
}
</style>
