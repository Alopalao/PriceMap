<script setup lang="ts">
// @ts-ignore - module resolved in frontend package build
import L from 'leaflet'
// @ts-ignore - side-effect stylesheet import resolved by Vite
import 'leaflet/dist/leaflet.css'
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { api } from '../services/api'

type RouteStop = {
  storeId: string
  storeName: string
  address?: string
  subtotal: number
  lat?: number
  lng?: number
}

type PurchasePlan = {
  items: Array<{
    storeName: string
    itemName: string
    quantity: number
    price: number
    lineTotal: number
  }>
  mixedTotal: number
  singleStoreBest: null | {
    storeName: string
    total: number
  }
  savings: number
  routeStops: RouteStop[]
}

type StartLocation = {
  label?: string
  lat: number
  lng: number
}

type Purchase = {
  id: string
  createdAt: string
  plan: PurchasePlan
  startLocation?: StartLocation | null
}

const route = useRoute()
const router = useRouter()
const purchase = ref<Purchase | null>(null)
const status = ref('')
const mapContainer = ref<HTMLElement | null>(null)
let routeMap: any = null

const orderedStops = computed<RouteStop[]>(() => {
  const stops = (purchase.value?.plan.routeStops ?? []).filter(
    (stop: RouteStop) => typeof stop.lat === 'number' && typeof stop.lng === 'number'
  )
  return stops
})

const renderMap = () => {
  if (!mapContainer.value || !purchase.value || orderedStops.value.length === 0) {
    return
  }

  if (routeMap) {
    routeMap.remove()
    routeMap = null
  }

  routeMap = L.map(mapContainer.value)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
  }).addTo(routeMap)

  const points: Array<[number, number]> = orderedStops.value.map((stop: RouteStop) => [stop.lat as number, stop.lng as number])

  const start = purchase.value.startLocation
  if (start && typeof start.lat === 'number' && typeof start.lng === 'number') {
    points.unshift([start.lat, start.lng])
    L.circleMarker([start.lat, start.lng], {
      radius: 9,
      color: '#0c6b3f',
      fillColor: '#34a853',
      fillOpacity: 0.95,
      weight: 2,
    })
      .addTo(routeMap)
      .bindPopup(`Start: ${start.label || 'Saved start location'}`)
  }

  const polyline = L.polyline(points, { color: '#1c3f8f', weight: 5, opacity: 0.8 }).addTo(routeMap)

  orderedStops.value.forEach((stop: RouteStop, index: number) => {
    L.circleMarker([stop.lat as number, stop.lng as number], {
      radius: 8,
      color: '#1c3f8f',
      fillColor: '#2f71d7',
      fillOpacity: 0.9,
      weight: 2,
    })
      .addTo(routeMap)
      .bindPopup(`${index + 1}. ${stop.storeName}<br/>${stop.address ?? ''}<br/>Subtotal: $${stop.subtotal.toFixed(2)}`)
  })

  routeMap.fitBounds(polyline.getBounds(), { padding: [24, 24] })
}

onMounted(async () => {
  const purchaseId = String(route.params.purchaseId || '')
  if (!purchaseId) {
    router.push('/history')
    return
  }

  try {
    const { data } = await api.get(`/api/purchase/${purchaseId}`)
    purchase.value = data.purchase
    await nextTick()
    renderMap()
  } catch {
    status.value = 'Unable to load purchase route.'
  }
})

onBeforeUnmount(() => {
  if (routeMap) {
    routeMap.remove()
    routeMap = null
  }
})
</script>

<template>
  <section class="card">
    <h2>Saved Route</h2>
    <p v-if="purchase">Saved: {{ new Date(purchase.createdAt).toLocaleString() }}</p>
    <p v-if="purchase">Total: ${{ purchase.plan.mixedTotal.toFixed(2) }}</p>

    <div ref="mapContainer" class="route-map" aria-label="Saved purchase route map"></div>

    <ul v-if="purchase" class="history-list">
      <li v-for="stop in orderedStops" :key="stop.storeId" class="history-item">
        {{ stop.storeName }} - {{ stop.address }} - ${{ stop.subtotal.toFixed(2) }}
      </li>
    </ul>

    <p v-if="status" class="error">{{ status }}</p>
    <button class="button" @click="router.push('/history')">Back to History</button>
  </section>
</template>
