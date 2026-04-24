import { createRouter, createWebHistory } from 'vue-router'

import AuthView from './views/AuthView.vue'
import ChatView from './views/ChatView.vue'
import HistoryView from './views/HistoryView.vue'
import HomeView from './views/HomeView.vue'
import PlannerView from './views/PlannerView.vue'
import PriceHistoryView from './views/PriceHistoryView.vue'
import PurchaseRouteView from './views/PurchaseRouteView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomeView },
    { path: '/auth', name: 'auth', component: AuthView },
    { path: '/planner', name: 'planner', component: PlannerView },
    { path: '/history', name: 'history', component: HistoryView },
    { path: '/history/:purchaseId', name: 'purchase-route', component: PurchaseRouteView },
    { path: '/prices', name: 'prices', component: PriceHistoryView },
    { path: '/chat', name: 'chat', component: ChatView },
  ],
})

export default router
