import { QueryClient } from '@tanstack/react-query'
import axios, { AxiosError, AxiosInstance, AxiosRequestConfig } from 'axios'

import { getApiBaseUrl } from '../config/env'

export type ApiErrorPayload = {
  detail?: unknown
  message?: unknown
}

export class ApiClientError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly correlationId?: string,
  ) {
    super(message)
    this.name = 'ApiClientError'
  }
}

export const createCorrelationId = (): string => {
  const cryptoApi = globalThis.crypto
  if (typeof cryptoApi?.randomUUID === 'function') {
    return cryptoApi.randomUUID()
  }

  const bytes = new Uint8Array(16)
  if (typeof cryptoApi?.getRandomValues === 'function') {
    cryptoApi.getRandomValues(bytes)
  } else {
    for (let index = 0; index < bytes.length; index += 1) {
      bytes[index] = Math.floor(Math.random() * 256)
    }
  }

  bytes[6] = (bytes[6]! & 0x0f) | 0x40
  bytes[8] = (bytes[8]! & 0x3f) | 0x80
  const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0'))
  return `${hex.slice(0, 4).join('')}-${hex.slice(4, 6).join('')}-${hex.slice(6, 8).join('')}-${hex.slice(8, 10).join('')}-${hex.slice(10).join('')}`
}

const createApiClient = (): AxiosInstance => {
  const client = axios.create({
    baseURL: getApiBaseUrl(),
    timeout: 300_000,
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    withCredentials: true,
  })

  client.interceptors.request.use((config) => {
    const correlationId = createCorrelationId()
    config.headers['X-Correlation-ID'] = correlationId
    config.headers['X-Frontend-Request'] = 'true'
    return config
  })

  client.interceptors.response.use(
    (response) => response,
    (error: AxiosError<ApiErrorPayload>) => {
      const response = error.response
      const detailValue = response?.data?.detail ?? response?.data?.message
      const detail = typeof detailValue === 'string'
        ? detailValue
        : detailValue
          ? JSON.stringify(detailValue)
          : error.message
      const status = response?.status ?? error.status ?? 500
      const correlationId = response?.headers['x-correlation-id'] as string | undefined
      return Promise.reject(new ApiClientError(detail, status, correlationId))
    },
  )

  return client
}

export const apiClient = createApiClient()

export const apiQueryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
    mutations: {
      retry: false,
    },
  },
})

export const request = async <T>(config: AxiosRequestConfig): Promise<T> => {
  const response = await apiClient.request<T>(config)
  return response.data
}
