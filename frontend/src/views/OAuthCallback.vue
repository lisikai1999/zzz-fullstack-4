<template>
  <div class="min-h-screen flex items-center justify-center">
    <p class="text-gray-500">正在验证登录...</p>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

onMounted(async () => {
  const token = route.query.token
  if (token) {
    auth.setToken(token)
    await auth.fetchUser()
    router.push('/')
  } else {
    router.push('/login')
  }
})
</script>
