<script setup lang="ts">
import { ref } from 'vue'

import { api } from '../services/api'

type ChatMessage = {
  role: 'user' | 'assistant'
  text: string
}

const input = ref('')
const loading = ref(false)
const status = ref('')
const messages = ref<ChatMessage[]>([
  { role: 'assistant', text: 'Ask me about prices, cheapest stores, or grocery planning from the database.' },
])

const sendMessage = async () => {
  const message = input.value.trim()
  if (!message || loading.value) {
    return
  }

  messages.value.push({ role: 'user', text: message })
  input.value = ''
  loading.value = true
  status.value = ''

  try {
    const { data } = await api.post('/api/ai/chat', { message })
    messages.value.push({ role: 'assistant', text: data.answer ?? 'No answer returned.' })
  } catch {
    status.value = 'Chat request failed. Please try again.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="card chat-wrap">
    <h2>PriceMap Chat</h2>
    <p>Powered by Gemini with live access to your database snapshot.</p>

    <div class="chat-log">
      <article v-for="(message, index) in messages" :key="index" class="chat-bubble" :class="message.role">
        <strong>{{ message.role === 'user' ? 'You' : 'PriceMap AI' }}</strong>
        <p>{{ message.text }}</p>
      </article>
    </div>

    <div class="chat-input-row">
      <input v-model="input" placeholder="Ask about item prices and stores..." @keydown.enter="sendMessage" />
      <button class="button primary" :disabled="loading" @click="sendMessage">Send</button>
    </div>

    <p v-if="status" class="error">{{ status }}</p>
  </section>
</template>
