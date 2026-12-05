<script setup lang="ts">
import type { FormInstance, FormRules } from 'element-plus'
import { ref } from 'vue'

import type { CommonFormField } from './types'

defineOptions({ name: 'CommonForm' })

const props = withDefaults(
  defineProps<{
    fields: CommonFormField[]
    rules?: FormRules
    labelPosition?: 'left' | 'right' | 'top'
    labelWidth?: string | number
    columns?: number
    loading?: boolean
    disabled?: boolean
    showActions?: boolean
    showReset?: boolean
    submitText?: string
    resetText?: string
  }>(),
  {
    rules: () => ({}),
    labelPosition: 'top',
    labelWidth: '',
    columns: 1,
    loading: false,
    disabled: false,
    showActions: true,
    showReset: false,
    submitText: '提交',
    resetText: '重置',
  },
)

const emit = defineEmits<{
  submit: []
  reset: []
}>()

const model = defineModel<Record<string, unknown>>({ required: true })
const formRef = ref<FormInstance>()

async function validate(): Promise<boolean> {
  return (await formRef.value?.validate().catch(() => false)) ?? false
}

async function handleSubmit(): Promise<void> {
  if (await validate()) {
    emit('submit')
  }
}

function resetFields(): void {
  formRef.value?.resetFields()
  emit('reset')
}

function clearValidate(propsToClear?: string | string[]): void {
  formRef.value?.clearValidate(propsToClear)
}

defineExpose({ validate, resetFields, clearValidate, formRef })
</script>

<template>
  <ElForm
    ref="formRef"
    class="common-form"
    :model="model"
    :rules="props.rules"
    :label-position="labelPosition"
    :label-width="labelWidth"
    :disabled="disabled"
    @submit.prevent="handleSubmit"
  >
    <ElRow :gutter="20">
      <template v-for="field in fields" :key="field.prop">
        <ElCol v-if="!field.hidden" :span="field.span ?? 24 / columns">
          <ElFormItem :label="field.label" :prop="field.prop" :rules="field.rules">
            <slot :name="field.prop" :field="field" :model="model">
              <ElSelect
                v-if="field.type === 'select'"
                v-model="model[field.prop]"
                :placeholder="field.placeholder ?? `请选择${field.label}`"
                :disabled="field.disabled"
                :clearable="field.clearable ?? true"
              >
                <ElOption
                  v-for="option in field.options"
                  :key="String(option.value)"
                  :label="option.label"
                  :value="option.value"
                  :disabled="option.disabled"
                />
              </ElSelect>

              <ElInputNumber
                v-else-if="field.type === 'number'"
                v-model="model[field.prop]"
                :disabled="field.disabled"
                :min="field.min"
                :max="field.max"
                :step="field.step"
              />

              <ElDatePicker
                v-else-if="field.type === 'date'"
                v-model="model[field.prop]"
                type="date"
                value-format="YYYY-MM-DD"
                :placeholder="field.placeholder ?? `请选择${field.label}`"
                :disabled="field.disabled"
                :clearable="field.clearable ?? true"
              />

              <ElSwitch
                v-else-if="field.type === 'switch'"
                v-model="model[field.prop]"
                :disabled="field.disabled"
                :active-text="field.activeText"
                :inactive-text="field.inactiveText"
              />

              <ElInput
                v-else
                v-model="model[field.prop]"
                :type="
                  field.type === 'password'
                    ? 'password'
                    : field.type === 'textarea'
                      ? 'textarea'
                      : 'text'
                "
                :placeholder="field.placeholder ?? `请输入${field.label}`"
                :disabled="field.disabled"
                :clearable="field.clearable ?? field.type !== 'password'"
                :show-password="field.type === 'password'"
                :autocomplete="field.autocomplete"
                :rows="field.rows"
              />
            </slot>
          </ElFormItem>
        </ElCol>
      </template>
    </ElRow>

    <slot name="actions" :submit="handleSubmit" :reset="resetFields">
      <div v-if="showActions" class="common-form__actions">
        <ElButton v-if="showReset" @click="resetFields">{{ resetText }}</ElButton>
        <ElButton type="primary" native-type="submit" :loading="loading">
          {{ submitText }}
        </ElButton>
      </div>
    </slot>
  </ElForm>
</template>

<style scoped lang="scss">
.common-form {
  :deep(.el-select),
  :deep(.el-date-editor) {
    width: 100%;
  }

  &__actions {
    display: flex;
    justify-content: flex-end;
    gap: 12px;
  }
}
</style>
