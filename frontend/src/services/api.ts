import axios from 'axios'

export const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',
  timeout: 15000,
})

export type User = {
  id: string
  name: string
  email: string
  homeAddress: string
  preferredStores: string[]
}

export type CatalogItem = {
  id: string
  name: string
  category: string
  image: string
}

export type CartItem = {
  itemId: string
  quantity: number
}

export type RouteStop = {
  storeId: string
  storeName: string
  address?: string
  subtotal: number
  lat?: number
  lng?: number
}

export type PurchasePlan = {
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

export type PriceHistoryRow = {
  storeId: string
  storeName: string
  storeAddress: string
  itemId: string
  itemName: string
  price: number
  capturedAt: string
}
