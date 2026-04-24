<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { api, type User } from '../services/api'

type Purchase = {
  id: string
  createdAt: string
  plan: {
    mixedTotal: number
    savings: number
    routeStops: Array<{ storeName: string; subtotal: number }>
  }
}

const router = useRouter()
const user = ref<User | null>(null)
const history = ref<Purchase[]>([])
const status = ref('')

onMounted(async () => {
  const stored = localStorage.getItem('pricemap_user')
  if (!stored) {
    router.push('/auth')
    return
  }

  user.value = JSON.parse(stored)
  const userId = user.value?.id
  if (!userId) {
    router.push('/auth')
    return
  }

  try {
    const { data } = await api.get(`/api/purchases/${userId}`)
    history.value = data.history
  } catch {
    status.value = 'Unable to load history.'
  }
})
</script>

<template>
  <section class="card">
    <h2>Purchase history</h2>
    <p v-if="user">User: {{ user.name }}</p>

    <ul v-if="history.length > 0" class="history-list">
      <li v-for="purchase in history" :key="purchase.id" class="history-item">
        <p>Date: {{ new Date(purchase.createdAt).toLocaleString() }}</p>
        <p>Total: ${{ purchase.plan.mixedTotal.toFixed(2) }}</p>
        <p>Savings: ${{ purchase.plan.savings.toFixed(2) }}</p>
        <p>
          Stops:
          {{ purchase.plan.routeStops.map((stop) => stop.storeName).join(', ') }}
        </p>
        <button class="button" @click="router.push(`/history/${purchase.id}`)">See Route</button>
      </li>
    </ul>

    <p v-else>No purchases yet.</p>
    <p v-if="status" class="status">{{ status }}</p>
  </section>
</template>
