import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'

describe('Pinia initialization', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('creates an active store container', () => {
    expect(createPinia()).toBeDefined()
  })
})
