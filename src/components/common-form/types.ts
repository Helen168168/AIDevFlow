import type { FormItemRule } from 'element-plus'

export type CommonFormFieldType =
  | 'input'
  | 'password'
  | 'textarea'
  | 'select'
  | 'number'
  | 'date'
  | 'switch'

export interface CommonFormOption {
  label: string
  value: string | number | boolean
  disabled?: boolean
}

export interface CommonFormField {
  prop: string
  label: string
  type?: CommonFormFieldType
  placeholder?: string
  options?: CommonFormOption[]
  rules?: FormItemRule | FormItemRule[]
  disabled?: boolean
  hidden?: boolean
  span?: number
  autocomplete?: string
  clearable?: boolean
  rows?: number
  min?: number
  max?: number
  step?: number
  activeText?: string
  inactiveText?: string
}
