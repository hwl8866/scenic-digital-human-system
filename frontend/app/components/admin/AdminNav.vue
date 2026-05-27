<template>
  <nav
    style="width: 240px; min-height: 100vh; border-right: 1px solid #ddd; padding: 24px 16px; box-sizing: border-box;"
  >
    <div style="margin-bottom: 24px;">
      <h2 style="margin: 0; font-size: 20px;">知识库管理</h2>
    </div>

    <ul style="list-style: none; padding: 0; margin: 0; display: grid; gap: 8px;">
      <li v-for="item in navItems" :key="item.to">
        <NuxtLink
          :to="item.to"
          :style="linkStyle(item.to)"
        >
          <strong>{{ item.label }}</strong>
        </NuxtLink>
      </li>
    </ul>
  </nav>
</template>

<script setup lang="ts">
const route = useRoute()

const navItems = [
  {
    to: '/admin/dashboard',
    label: '总览',
  },
  {
    to: '/admin/scenic-spots',
    label: '景点管理',
  },
  {
    to: '/admin/routes',
    label: '路线管理',
  },
  {
    to: '/admin/knowledge',
    label: '知识库管理',
  },
  {
    to: '/admin/avatars',
    label: '数字人配置',
  },
]

function linkStyle(target: string) {
  const active = route.path === target

  return {
    display: 'block',
    padding: '12px 14px',
    borderRadius: '8px',
    textDecoration: 'none',
    color: active ? '#111' : '#333',
    background: active ? '#f3f4f6' : 'transparent',
    border: active ? '1px solid #d1d5db' : '1px solid transparent',
  }
}
</script>
