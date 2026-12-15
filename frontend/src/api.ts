import axios from 'axios'

export interface User {
  id: string
  username: string
  role: string
}

let accessToken: string | null = null
let refreshToken: string | null = null
let refreshPromise: Promise<void> | null = null
let generation = 0

const authClient = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

export const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

export function clearSession() {
  generation++
  accessToken = null
  refreshToken = null
  refreshPromise = null
}

api.interceptors.request.use(config => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }
  return config
})

async function refreshSession() {
  if (!refreshToken) throw new Error('Session expired')

  const currentGeneration = generation

  const response = await authClient.post('/auth/refresh', {
    refresh_token: refreshToken,
  })

  if (currentGeneration !== generation) {
    throw new Error('Session changed')
  }

  if (!response.data.access_token) {
    throw new Error('Refresh failed')
  }

  accessToken = response.data.access_token
  refreshToken = response.data.refresh_token || refreshToken
}

api.interceptors.response.use(
  response => response,
  async error => {
    const config = error.config

    if (
      error.response?.status === 401 &&
      config &&
      !config._retry &&
      refreshToken
    ) {
      config._retry = true
      const currentGeneration = generation

      try {
        if (!refreshPromise) {
          refreshPromise = refreshSession().finally(() => {
            if (currentGeneration === generation) {
              refreshPromise = null
            }
          })
        }

        await refreshPromise

        if (currentGeneration !== generation) {
          throw new Error('Session changed')
        }

        config.headers.Authorization = `Bearer ${accessToken}`

        return api(config)
      } catch {
        if (currentGeneration === generation) {
          clearSession()
          window.dispatchEvent(new Event('session-expired'))
        }
      }
    }

    return Promise.reject(error)
  }
)

export async function login(username: string, password: string) {
  clearSession()

  const response = await authClient.post('/auth/login', {
    username,
    password,
  })

  accessToken = response.data.access_token
  refreshToken = response.data.refresh_token

  try {
    const profile = await api.get<User>('/auth/me')
    return profile.data
  } catch (error) {
    clearSession()
    throw error
  }
}

export async function demoLogin() {
  clearSession()

  const response = await authClient.post('/auth/demo')
  accessToken = response.data.access_token

  try {
    const profile = await api.get<User>('/auth/me')
    return profile.data
  } catch (error) {
    clearSession()
    throw error
  }
}

export async function logout() {
  try {
    if (accessToken) {
      await authClient.post('/auth/logout', null, {
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      })
    }
  } finally {
    clearSession()
  }
}

export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail

    if (typeof detail === 'string') return detail

    if (Array.isArray(detail)) {
      return detail.map(x => x.msg || 'Validation error').join('; ')
    }

    return error.message
  }

  return error instanceof Error
    ? error.message
    : 'Unexpected error'
}