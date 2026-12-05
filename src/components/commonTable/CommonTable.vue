<script setup lang="ts">
import type { TableInstance } from 'element-plus'
import { ref } from 'vue'

import type {
  CommonTableColumn,
  CommonTablePagination,
  CommonTableRow,
  CommonTableSort,
} from './types'

defineOptions({ name: 'CommonTable' })

withDefaults(
  defineProps<{
    data: CommonTableRow[]
    columns: CommonTableColumn[]
    rowKey?: string | ((row: CommonTableRow) => string | number)
    loading?: boolean
    border?: boolean
    stripe?: boolean
    size?: 'large' | 'default' | 'small'
    height?: string | number
    maxHeight?: string | number
    emptyText?: string
    highlightCurrentRow?: boolean
    pagination?: CommonTablePagination
  }>(),
  {
    rowKey: 'id',
    loading: false,
    border: false,
    stripe: true,
    size: 'default',
    height: undefined,
    maxHeight: undefined,
    emptyText: '暂无数据',
    highlightCurrentRow: false,
    pagination: undefined,
  },
)

const emit = defineEmits<{
  'selection-change': [rows: CommonTableRow[]]
  'sort-change': [sort: CommonTableSort]
  'row-click': [row: CommonTableRow]
  'page-change': [page: number]
  'page-size-change': [size: number]
}>()

const tableRef = ref<TableInstance>()

function getSelectionRows(): CommonTableRow[] {
  return tableRef.value?.getSelectionRows() ?? []
}

function clearSelection(): void {
  tableRef.value?.clearSelection()
}

function toggleRowSelection(row: CommonTableRow, selected?: boolean): void {
  tableRef.value?.toggleRowSelection(row, selected)
}

function setCurrentRow(row?: CommonTableRow): void {
  tableRef.value?.setCurrentRow(row)
}

function doLayout(): void {
  tableRef.value?.doLayout()
}

defineExpose({ getSelectionRows, clearSelection, toggleRowSelection, setCurrentRow, doLayout })
</script>

<template>
  <div class="common-table">
    <div v-if="$slots.header" class="common-table__header">
      <slot name="header" />
    </div>

    <ElTable
      ref="tableRef"
      v-loading="loading"
      :data="data"
      :row-key="rowKey"
      :border="border"
      :stripe="stripe"
      :size="size"
      :height="height"
      :max-height="maxHeight"
      :empty-text="emptyText"
      :highlight-current-row="highlightCurrentRow"
      @selection-change="emit('selection-change', $event)"
      @sort-change="emit('sort-change', $event)"
      @row-click="emit('row-click', $event)"
    >
      <ElTableColumn
        v-for="column in columns"
        :key="column.prop ?? column.type ?? column.label"
        :prop="column.prop"
        :label="column.label"
        :type="column.type"
        :width="column.width"
        :min-width="column.minWidth"
        :align="column.align"
        :header-align="column.headerAlign"
        :fixed="column.fixed"
        :sortable="column.sortable"
        :show-overflow-tooltip="column.showOverflowTooltip ?? true"
        :selectable="column.selectable"
        :formatter="column.formatter"
      >
        <template v-if="column.type !== 'selection'" #default="scope">
          <slot
            :name="column.slot ?? column.prop ?? 'default'"
            :row="scope.row"
            :column="column"
            :index="scope.$index"
            :value="column.prop ? scope.row[column.prop] : undefined"
          >
            {{ column.prop ? scope.row[column.prop] : '' }}
          </slot>
        </template>
        <template v-if="$slots[`header-${column.slot ?? column.prop}`]" #header="scope">
          <slot
            :name="`header-${column.slot ?? column.prop}`"
            :column="scope.column"
            :config="column"
          />
        </template>
      </ElTableColumn>

      <template v-if="$slots.empty" #empty>
        <slot name="empty" />
      </template>
      <template v-if="$slots.append" #append>
        <slot name="append" />
      </template>
    </ElTable>

    <div v-if="pagination" class="common-table__pagination">
      <ElPagination
        :current-page="pagination.currentPage"
        :page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="pagination.pageSizes ?? [10, 20, 50, 100]"
        :layout="pagination.layout ?? 'total, sizes, prev, pager, next, jumper'"
        :background="pagination.background ?? true"
        :small="pagination.small"
        :hide-on-single-page="pagination.hideOnSinglePage"
        @update:current-page="emit('page-change', $event)"
        @update:page-size="emit('page-size-change', $event)"
      />
    </div>
  </div>
</template>

<style scoped lang="scss">
.common-table {
  width: 100%;

  &__header {
    margin-bottom: 16px;
  }

  &__pagination {
    display: flex;
    justify-content: flex-end;
    margin-top: 16px;
  }
}
</style>
