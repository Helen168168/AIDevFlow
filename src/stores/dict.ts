import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useDictStore = defineStore('dict', () => {
  const dict = ref<Record<string, unknown[]>>({})

  function getDict<T = unknown>(key: string): T[] | undefined {
    return dict.value[key] as T[] | undefined
  }

  function setDict<T>(key: string, value: T[]): void {
    dict.value[key] = value
  }

  function removeDict(key: string): void {
    delete dict.value[key]
  }

  function clearDict(): void {
    dict.value = {}
  }

  return { dict, getDict, setDict, removeDict, clearDict }
})
