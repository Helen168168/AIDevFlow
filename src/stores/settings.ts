import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

const SETTINGS_KEY = 'layoutSettings'

interface LayoutSettings {
  theme: string
  sideTheme: 'dark' | 'light'
  topNav: boolean
  tagsView: boolean
  fixedHeader: boolean
  sidebarLogo: boolean
  dynamicTitle: boolean
}

const defaults: LayoutSettings = {
  theme: '#409eff',
  sideTheme: 'dark',
  topNav: false,
  tagsView: true,
  fixedHeader: true,
  sidebarLogo: true,
  dynamicTitle: true,
}

function restoreSettings(): LayoutSettings {
  try {
    const storedSettings = JSON.parse(localStorage.getItem(SETTINGS_KEY) ?? '{}') as unknown
    return typeof storedSettings === 'object' && storedSettings !== null
      ? { ...defaults, ...storedSettings }
      : { ...defaults }
  } catch {
    return { ...defaults }
  }
}

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<LayoutSettings>(restoreSettings())
  const pageTitle = ref('')

  function changeSetting<K extends keyof LayoutSettings>(key: K, value: LayoutSettings[K]): void {
    settings.value[key] = value
  }

  function setPageTitle(title: string): void {
    pageTitle.value = title
  }

  function resetSettings(): void {
    settings.value = { ...defaults }
  }

  watch(settings, (value) => localStorage.setItem(SETTINGS_KEY, JSON.stringify(value)), {
    deep: true,
  })

  return { settings, pageTitle, changeSetting, setPageTitle, resetSettings }
})
