import { defineStore } from 'pinia'
import { ref } from 'vue'

export type DeviceType = 'desktop' | 'mobile'
export type ComponentSize = 'large' | 'default' | 'small'

const SIDEBAR_KEY = 'sidebarOpened'
const SIZE_KEY = 'componentSize'

export const useAppStore = defineStore('app', () => {
  const sidebarOpened = ref(localStorage.getItem(SIDEBAR_KEY) !== 'false')
  const sidebarHidden = ref(false)
  const sidebarWithoutAnimation = ref(false)
  const device = ref<DeviceType>('desktop')
  const size = ref<ComponentSize>(
    (localStorage.getItem(SIZE_KEY) as ComponentSize | null) ?? 'default',
  )

  function toggleSidebar(): void {
    sidebarOpened.value = !sidebarOpened.value
    sidebarWithoutAnimation.value = false
    localStorage.setItem(SIDEBAR_KEY, String(sidebarOpened.value))
  }

  function closeSidebar(withoutAnimation = false): void {
    sidebarOpened.value = false
    sidebarWithoutAnimation.value = withoutAnimation
    localStorage.setItem(SIDEBAR_KEY, 'false')
  }

  function setSidebarHidden(hidden: boolean): void {
    sidebarHidden.value = hidden
  }

  function setDevice(value: DeviceType): void {
    device.value = value
  }

  function setSize(value: ComponentSize): void {
    size.value = value
    localStorage.setItem(SIZE_KEY, value)
  }

  return {
    sidebarOpened,
    sidebarHidden,
    sidebarWithoutAnimation,
    device,
    size,
    toggleSidebar,
    closeSidebar,
    setSidebarHidden,
    setDevice,
    setSize,
  }
})
