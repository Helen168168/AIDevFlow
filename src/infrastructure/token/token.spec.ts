import { beforeEach, describe, expect, it } from 'vitest'

import { getToken, removeToken, setToken } from './index'

describe('token storage', () => {
  beforeEach(() => localStorage.clear())

  it('stores and updates the single token', () => {
    setToken('old-token')
    setToken('new-token')
    expect(getToken()).toBe('new-token')
  })

  it('removes the token on logout', () => {
    setToken('token')
    removeToken()
    expect(getToken()).toBeNull()
  })
})
