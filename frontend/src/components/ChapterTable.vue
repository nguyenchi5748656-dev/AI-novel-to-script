<template>
  <div v-if="data?.chapters?.length">
    <table>
      <thead>
        <tr><th>#</th><th>类型</th><th>标题</th><th>字符</th><th>Token</th></tr>
      </thead>
      <tbody>
        <tr v-for="c in data.chapters" :key="c.index">
          <td>{{ c.index }}</td>
          <td><span class="badge">{{ c.type }}</span></td>
          <td>{{ c.title }}</td>
          <td>{{ c.char_count?.toLocaleString() }}</td>
          <td>{{ c.token_estimate?.toLocaleString() }}</td>
        </tr>
      </tbody>
    </table>
  </div>
  <div class="warn-box" v-if="data?.warnings?.length">
    <div class="warn-line" v-for="(w, i) in data.warnings" :key="i">[WARN] {{ w }}</div>
  </div>
</template>

<script setup>
defineProps({ data: Object })
</script>
