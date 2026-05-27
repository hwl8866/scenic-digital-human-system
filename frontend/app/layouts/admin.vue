<template>
  <div style="display: flex; min-height: 100vh; background: #fafafa;">
    <AdminNav />
    <div style="flex: 1; min-width: 0;">
      <header style="border-bottom: 1px solid #ddd; background: #fff; padding: 16px 24px;">
        <div style="display: flex; align-items: center; justify-content: space-between;">
          <div>
            <p style="margin: 0; font-size: 12px; color: #666;">Scenic Digital Human System</p>
            <h1 style="margin: 4px 0 0; font-size: 18px;">后台工作区</h1>
          </div>
          <NuxtLink to="/" style="color: #2563eb; text-decoration: none;">返回首页</NuxtLink>
        </div>
      </header>

      <div>
        <slot />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import AdminNav from '../components/admin/AdminNav.vue'
</script>
