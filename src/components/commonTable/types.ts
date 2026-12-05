import type { TableColumnCtx } from 'element-plus'

export type CommonTableRow = Record<string, unknown>

export type CommonTableColumnType = 'default' | 'selection' | 'index' | 'expand'

export interface CommonTableColumn<Row extends CommonTableRow = CommonTableRow> {
  prop?: keyof Row & string
  label?: string
  type?: CommonTableColumnType
  slot?: string
  width?: string | number
  minWidth?: string | number
  align?: 'left' | 'center' | 'right'
  headerAlign?: 'left' | 'center' | 'right'
  fixed?: boolean | 'left' | 'right'
  sortable?: boolean | 'custom'
  showOverflowTooltip?: boolean
  selectable?: (row: Row, index: number) => boolean
  formatter?: (row: Row, column: TableColumnCtx<Row>, cellValue: unknown, index: number) => string
}

export interface CommonTablePagination {
  currentPage: number
  pageSize: number
  total: number
  pageSizes?: number[]
  layout?: string
  background?: boolean
  small?: boolean
  hideOnSinglePage?: boolean
}

export interface CommonTableSort {
  column: TableColumnCtx<CommonTableRow>
  prop: string
  order: 'ascending' | 'descending' | null
}
