/// <reference types="vite/client" />

const requiredEnvironment = (name: string, fallback?: string): string => {
  const value = import.meta.env[name] ?? fallback
  if (!value && name.startsWith('VITE_')) {
    throw new Error(`Missing required environment variable: ${name}`)
  }
  return value ?? ''
}

export const getApiBaseUrl = (): string => {
  const configuredUrl = requiredEnvironment('VITE_API_BASE_URL', '/')
  return configuredUrl.replace(/\/$/, '')
}

export const appConfig = {
  name: requiredEnvironment('VITE_APP_NAME', 'Tenant Safety Console'),
  enableDeveloperTools: requiredEnvironment('VITE_ENABLE_DEVELOPER_TOOLS', 'true') === 'true',
}
