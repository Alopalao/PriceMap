<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import { api, type CatalogItem, type PriceHistoryRow } from '../services/api'

const catalog = ref<CatalogItem[]>([])
const selectedItemId = ref('')
const rows = ref<PriceHistoryRow[]>([])
const status = ref('')

const selectedItem = computed(() => catalog.value.find((item) => item.id === selectedItemId.value) ?? null)

const loadCatalog = async () => {
  const { data } = await api.get('/api/catalog')
  catalog.value = data.items
  if (catalog.value.length > 0 && !selectedItemId.value) {
    selectedItemId.value = catalog.value[0].id
  }
}

const loadHistory = async () => {
  if (!selectedItemId.value) {
    return
  }

  status.value = ''
  try {
    const { data } = await api.get(`/api/price-history/${selectedItemId.value}`)
    rows.value = data.rows
  } catch {
    rows.value = []
    status.value = 'Unable to load price history.'
  }
}

onMounted(async () => {
  await loadCatalog()
  await loadHistory()
})

watch(selectedItemId, async () => {
  await loadHistory()
})
</script>

<template>
  <section class="card">
    <h2>Price History</h2>
    <p>Track how prices changed over the last 14 days in your nearby stores.</p>

    <label class="inline-field">
      Select product
      <select v-model="selectedItemId">
        <option v-for="item in catalog" :key="item.id" :value="item.id">{{ item.name }}</option>
      </select>
    </label>

    <p v-if="selectedItem">Selected: {{ selectedItem.name }}</p>

    <div class="table-wrap" v-if="rows.length > 0">
      <table>
        <thead>
          <tr>
            <th>Date</th>
            <th>Store</th>
            <th>Price</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="`${row.storeId}-${row.itemId}-${row.capturedAt}`">
            <td>{{ new Date(row.capturedAt).toLocaleDateString() }}</td>
            <td>{{ row.storeName }}</td>
            <td>${{ row.price.toFixed(2) }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <p v-else>No price history available for this item yet.</p>
    <p v-if="status" class="error">{{ status }}</p>
  </section>
</template>
