<script setup lang="ts">
// @ts-ignore - module resolved in frontend package build
import L from 'leaflet'
// @ts-ignore - side-effect stylesheet import resolved by Vite
import 'leaflet/dist/leaflet.css'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { api, type CartItem, type CatalogItem, type User } from '../services/api'

type PlanResponse = {
  plan: {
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
    routeStops: Array<{
      storeId: string
      storeName: string
      address?: string
      subtotal: number
      lat?: number
      lng?: number
    }>
  }
}

type RouteStop = {
  storeId: string
  storeName: string
  address: string
  subtotal: number
  lat: number
  lng: number
}

type StartLocation = {
  label: string
  lat: number
  lng: number
}

const router = useRouter()
const user = ref<User | null>(null)
const catalog = ref<CatalogItem[]>([])
const loading = ref(false)
const status = ref('')
const plan = ref<PlanResponse['plan'] | null>(null)
const mapStatus = ref('')
const mapContainer = ref<HTMLElement | null>(null)
const startLabel = ref('11200 SW 8th St, Miami, FL 33199')
const startLat = ref('25.7566')
const startLng = ref('-80.3764')
const startLocation = ref<StartLocation | null>({
  label: '11200 SW 8th St, Miami, FL 33199',
  lat: 25.7566,
  lng: -80.3764,
})

let routeMap: any = null

const quantities = ref<Record<string, number>>({})

const selectedItems = computed<CartItem[]>(() => {
  return Object.entries(quantities.value)
    .filter(([, quantity]) => quantity > 0)
    .map(([itemId, quantity]) => ({ itemId, quantity }))
})

const routeStopsWithCoordinates = computed<RouteStop[]>(() => {
  return (plan.value?.routeStops ?? []).flatMap((stop) => {
    if (typeof stop.lat !== 'number' || typeof stop.lng !== 'number') {
      return []
    }
    return [
      {
        storeId: stop.storeId,
        storeName: stop.storeName,
        address: stop.address ?? '',
        subtotal: stop.subtotal,
        lat: stop.lat,
        lng: stop.lng,
      },
    ]
  })
})

const orderedRouteStops = computed<RouteStop[]>(() => {
  const stops = [...routeStopsWithCoordinates.value]
  if (stops.length === 0) {
    return stops
  }

  const start = startLocation.value
  if (!start && stops.length <= 1) {
    return stops
  }

  const remaining = [...stops]
  const ordered: RouteStop[] = []
  let currentLat = start ? start.lat : remaining[0].lat
  let currentLng = start ? start.lng : remaining[0].lng

  if (!start) {
    ordered.push(remaining.shift() as RouteStop)
  }

  while (remaining.length > 0) {
    let bestIndex = 0
    let bestDistance = Number.POSITIVE_INFINITY
    for (let i = 0; i < remaining.length; i += 1) {
      const candidate = remaining[i]
      const distance = Math.hypot(candidate.lat - currentLat, candidate.lng - currentLng)
      if (distance < bestDistance) {
        bestDistance = distance
        bestIndex = i
      }
    }
    const chosen = remaining.splice(bestIndex, 1)[0]
    ordered.push(chosen)
    currentLat = chosen.lat
    currentLng = chosen.lng
  }

  return ordered
})

const setManualStartLocation = () => {
  const lat = Number.parseFloat(startLat.value)
  const lng = Number.parseFloat(startLng.value)
  if (Number.isNaN(lat) || Number.isNaN(lng)) {
    status.value = 'Enter valid start latitude and longitude.'
    return
  }

  startLocation.value = {
    label: startLabel.value.trim() || 'Start location',
    lat,
    lng,
  }
  status.value = 'Start location updated.'
  if (plan.value) {
    renderRouteMap()
  }
}

const useBrowserLocation = () => {
  if (!navigator.geolocation) {
    status.value = 'Geolocation is not supported in this browser.'
    return
  }

  status.value = 'Getting your location...'
  navigator.geolocation.getCurrentPosition(
    (position) => {
      startLocation.value = {
        label: startLabel.value.trim() || 'My location',
        lat: position.coords.latitude,
        lng: position.coords.longitude,
      }
      startLat.value = position.coords.latitude.toFixed(6)
      startLng.value = position.coords.longitude.toFixed(6)
      status.value = 'Location captured from your device.'
      if (plan.value) {
        renderRouteMap()
      }
    },
    () => {
      status.value = 'Unable to access device location.'
    },
    { enableHighAccuracy: true, timeout: 12000 }
  )
}

const renderRouteMap = () => {
  if (!mapContainer.value || !plan.value) {
    return
  }

  const stops = orderedRouteStops.value
  if (stops.length === 0) {
    mapStatus.value = 'No coordinates available for route stops.'
    return
  }

  mapStatus.value = ''

  if (routeMap) {
    routeMap.remove()
    routeMap = null
  }

  routeMap = L.map(mapContainer.value)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
  }).addTo(routeMap)

  const points: Array<[number, number]> = stops.map((stop) => [stop.lat, stop.lng])
  if (startLocation.value) {
    points.unshift([startLocation.value.lat, startLocation.value.lng])
  }
  const polyline = L.polyline(points, { color: '#1c3f8f', weight: 5, opacity: 0.8 }).addTo(routeMap)

  if (startLocation.value) {
    L.circleMarker([startLocation.value.lat, startLocation.value.lng], {
      radius: 9,
      color: '#0c6b3f',
      fillColor: '#34a853',
      fillOpacity: 0.95,
      weight: 2,
    })
      .addTo(routeMap)
      .bindPopup(`Start: ${startLocation.value.label}`)
  }

  stops.forEach((stop, index) => {
    L.circleMarker([stop.lat, stop.lng], {
      radius: 8,
      color: '#1c3f8f',
      fillColor: '#2f71d7',
      fillOpacity: 0.9,
      weight: 2,
    })
      .addTo(routeMap)
      .bindPopup(`${index + 1}. ${stop.storeName}<br/>${stop.address}<br/>Subtotal: $${stop.subtotal.toFixed(2)}`)
  })

  routeMap.fitBounds(polyline.getBounds(), { padding: [24, 24] })
}

const loadCatalog = async () => {
  const { data } = await api.get('/api/catalog')
  catalog.value = data.items
}

const setQuantity = (itemId: string, next: number) => {
  quantities.value[itemId] = Math.max(0, next)
}

const generatePlan = async () => {
  if (!user.value) {
    router.push('/auth')
    return
  }
  if (selectedItems.value.length === 0) {
    status.value = 'Select at least one grocery item.'
    return
  }

  loading.value = true
  status.value = ''
  try {
    const { data } = await api.post<PlanResponse>('/api/plan', {
      userId: user.value.id,
      items: selectedItems.value,
    })
    plan.value = data.plan
  } catch (error: any) {
    status.value = error?.response?.data?.detail ?? 'Unable to generate plan'
  } finally {
    loading.value = false
  }
}

const savePurchase = async () => {
  if (!user.value || !plan.value) {
    return
  }

  await api.post('/api/purchases', {
    userId: user.value.id,
    plan: plan.value,
    startLocation: startLocation.value,
  })
  status.value = 'Purchase saved to history.'
}

onMounted(async () => {
  const stored = localStorage.getItem('pricemap_user')
  if (!stored) {
    router.push('/auth')
    return
  }

  user.value = JSON.parse(stored)
  await loadCatalog()
})

watch(
  () => plan.value,
  async (nextPlan) => {
    if (!nextPlan) {
      return
    }
    await nextTick()
    renderRouteMap()
  }
)

onBeforeUnmount(() => {
  if (routeMap) {
    routeMap.remove()
    routeMap = null
  }
})
</script>

<template>
  <section class="planner-wrap">
    <header class="card">
      <h2>Build your grocery list</h2>
      <p v-if="user">Signed in as {{ user.name }} ({{ user.email }})</p>
      <p v-if="user">Home: {{ user.homeAddress }}</p>

      <div class="start-location-grid">
        <label>
          Start label
          <input v-model="startLabel" placeholder="My current position" />
        </label>
        <label>
          Start latitude
          <input v-model="startLat" placeholder="25.761680" />
        </label>
        <label>
          Start longitude
          <input v-model="startLng" placeholder="-80.191790" />
        </label>
      </div>
      <div class="actions">
        <button class="button" @click="useBrowserLocation">Use My Location</button>
        <button class="button" @click="setManualStartLocation">Set Manual Start</button>
      </div>
      <p v-if="startLocation">
        Route start: {{ startLocation.label }} ({{ startLocation.lat.toFixed(5) }}, {{ startLocation.lng.toFixed(5) }})
      </p>
    </header>

    <section class="card">
      <h3>Select items by picture</h3>
      <div class="catalog-grid">
        <article v-for="item in catalog" :key="item.id" class="catalog-item">
          <img :src="item.image" :alt="item.name" />
          <h4>{{ item.name }}</h4>
          <p>{{ item.category }}</p>
          <div class="qty">
            <button class="button" @click="setQuantity(item.id, (quantities[item.id] ?? 0) - 1)">-</button>
            <span>{{ quantities[item.id] ?? 0 }}</span>
            <button class="button" @click="setQuantity(item.id, (quantities[item.id] ?? 0) + 1)">+</button>
          </div>
        </article>
      </div>
      <button class="button primary" :disabled="loading" @click="generatePlan">Generate Savings Plan</button>
    </section>

    <section v-if="plan" class="card">
      <h3>Plan summary</h3>
      <p>Total with mixed stores: ${{ plan.mixedTotal.toFixed(2) }}</p>
      <p v-if="plan.singleStoreBest">
        Best single store: {{ plan.singleStoreBest.storeName }} (${{ plan.singleStoreBest.total.toFixed(2) }})
      </p>
      <p class="savings">Savings: ${{ plan.savings.toFixed(2) }}</p>

      <h4>Stops</h4>
      <ul>
        <li v-for="stop in orderedRouteStops" :key="stop.storeId">
          {{ stop.storeName }} - {{ stop.address }} - ${{ stop.subtotal.toFixed(2) }}
        </li>
      </ul>

      <h4>Map route</h4>
      <div ref="mapContainer" class="route-map" aria-label="Route map"></div>
      <p v-if="mapStatus" class="status">{{ mapStatus }}</p>

      <h4>Item allocations</h4>
      <ul>
        <li v-for="choice in plan.items" :key="choice.itemName + choice.storeName">
          {{ choice.quantity }}x {{ choice.itemName }} at {{ choice.storeName }} (${{ choice.lineTotal.toFixed(2) }})
        </li>
      </ul>

      <div class="actions">
        <button class="button primary" @click="savePurchase">Save Purchase</button>
        <RouterLink class="button" to="/history">See History</RouterLink>
      </div>
    </section>

    <p v-if="status" class="status">{{ status }}</p>
  </section>
</template>
