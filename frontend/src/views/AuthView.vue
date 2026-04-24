<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { api, type User } from '../services/api'

type RegisterForm = {
  name: string
  email: string
  password: string
  homeAddress: string
}

type LoginForm = {
  email: string
  password: string
}

const router = useRouter()
const mode = ref<'login' | 'register'>('register')
const message = ref('')
const isLoading = ref(false)

const registerForm = ref<RegisterForm>({
  name: '',
  email: '',
  password: '',
  homeAddress: '',
})

const loginForm = ref<LoginForm>({
  email: '',
  password: '',
})

const saveSession = (user: User) => {
  localStorage.setItem('pricemap_user', JSON.stringify(user))
}

const submitRegister = async () => {
  message.value = ''
  isLoading.value = true
  try {
    const { data } = await api.post('/api/auth/register', registerForm.value)
    saveSession(data.user)
    router.push('/planner')
  } catch (error: any) {
    message.value = error?.response?.data?.detail ?? 'Unable to register'
  } finally {
    isLoading.value = false
  }
}

const submitLogin = async () => {
  message.value = ''
  isLoading.value = true
  try {
    const { data } = await api.post('/api/auth/login', loginForm.value)
    saveSession(data.user)
    router.push('/planner')
  } catch (error: any) {
    message.value = error?.response?.data?.detail ?? 'Unable to login'
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <section class="auth-wrap">
    <div class="tab-row">
      <button class="button" :class="{ active: mode === 'register' }" @click="mode = 'register'">Register</button>
      <button class="button" :class="{ active: mode === 'login' }" @click="mode = 'login'">Login</button>
    </div>

    <form v-if="mode === 'register'" class="card form" @submit.prevent="submitRegister">
      <h2>Create account</h2>
      <label>
        Name
        <input v-model="registerForm.name" required />
      </label>
      <label>
        Email
        <input v-model="registerForm.email" type="email" required />
      </label>
      <label>
        Password
        <input v-model="registerForm.password" type="password" required />
      </label>
      <label>
        Home address
        <input v-model="registerForm.homeAddress" required />
      </label>
      <button class="button primary" :disabled="isLoading">Register</button>
    </form>

    <form v-else class="card form" @submit.prevent="submitLogin">
      <h2>Login</h2>
      <label>
        Email
        <input v-model="loginForm.email" type="email" required />
      </label>
      <label>
        Password
        <input v-model="loginForm.password" type="password" required />
      </label>
      <button class="button primary" :disabled="isLoading">Login</button>
    </form>

    <p v-if="message" class="error">{{ message }}</p>
  </section>
</template>
