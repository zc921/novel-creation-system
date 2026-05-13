import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getProfile, updateProfile, type UserProfile, type UpdateProfilePayload } from '@/api/auth'

const TOKEN_KEY = 'auth_token'
const USER_KEY = 'auth_user'

export const useUserStore = defineStore('user', () => {
  const token = ref<string | null>(localStorage.getItem(TOKEN_KEY))
  const user = ref<UserProfile | null>(loadStoredUser())
  const loading = ref(false)

  const isAuthenticated = computed(() => !!token.value)

  function loadStoredUser(): UserProfile | null {
    try {
      const raw = localStorage.getItem(USER_KEY)
      return raw ? JSON.parse(raw) : null
    } catch {
      return null
    }
  }

  function setToken(newToken: string) {
    token.value = newToken
    localStorage.setItem(TOKEN_KEY, newToken)
  }

  function clearAuth() {
    token.value = null
    user.value = null
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  async function fetchUser() {
    if (!token.value) return
    loading.value = true
    try {
      const response = await getProfile()
      if (response.data) {
        user.value = response.data
        localStorage.setItem(USER_KEY, JSON.stringify(response.data))
      }
    } catch {
      clearAuth()
    } finally {
      loading.value = false
    }
  }

  async function updateUser(data: UpdateProfilePayload) {
    loading.value = true
    try {
      await updateProfile(data)
      await fetchUser()
    } finally {
      loading.value = false
    }
  }

  function isLoggedIn() {
    return !!token.value
  }

  async function initialize() {
    if (!token.value) return
    try {
      await fetchUser()
    } catch {
      clearAuth()
    }
  }

  return { user, token, loading, isAuthenticated, setToken, clearAuth, fetchUser, updateUser, isLoggedIn, initialize }
})
