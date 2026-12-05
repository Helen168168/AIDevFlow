<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { personnelPages } from '@/api/personnel'
import AppShell from '@/components/appShell/appShell.vue'
import type { Personnel } from '@/types/demo'

defineOptions({ name: 'PersonnelView' })

const loading = ref(false)
const records = ref<Personnel[]>([])
const total = ref(0)
const query = reactive({ pageNum: 1, pageSize: 8, keyword: '' })

async function loadData(): Promise<void> {
  loading.value = true
  try {
    const result = await personnelPages(query)
    records.value = result.records
    total.value = result.total
  } finally {
    loading.value = false
  }
}

function search(): void {
  query.pageNum = 1
  void loadData()
}
function reset(): void {
  query.keyword = ''
  query.pageNum = 1
  void loadData()
}
onMounted(loadData)
</script>

<template>
  <AppShell>
    <section class="heading">
      <div>
        <p>PERSONNEL</p>
        <h1>人员管理</h1>
        <span>验证 Axios POST、分页数据和角色路由权限。</span>
      </div>
      <ElTag type="success">动态路由页面</ElTag>
    </section>
    <section class="panel search">
      <ElInput
        v-model="query.keyword"
        clearable
        placeholder="搜索姓名、部门或岗位"
        @keyup.enter="search"
      /><ElButton type="primary" @click="search">查询</ElButton
      ><ElButton @click="reset">重置</ElButton>
    </section>
    <section class="panel table-panel">
      <ElTable v-loading="loading" :data="records" stripe>
        <ElTableColumn prop="id" label="编号" width="80" /><ElTableColumn
          prop="name"
          label="姓名"
        /><ElTableColumn prop="department" label="部门" /><ElTableColumn
          prop="role"
          label="岗位"
        /><ElTableColumn prop="email" label="邮箱" min-width="210" />
        <ElTableColumn label="状态" width="100"
          ><template #default="scope"
            ><ElTag :type="scope.row.status === 'enabled' ? 'success' : 'info'">{{
              scope.row.status === 'enabled' ? '正常' : '停用'
            }}</ElTag></template
          ></ElTableColumn
        >
      </ElTable>
      <ElPagination
        v-model:current-page="query.pageNum"
        background
        layout="total, prev, pager, next"
        :page-size="query.pageSize"
        :total="total"
        @current-change="loadData"
      />
    </section>
  </AppShell>
</template>

<style scoped lang="scss">
.heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 22px;
}
.heading p {
  margin: 0;
  color: #2667ff;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.14em;
}
.heading h1 {
  margin: 8px 0;
  font-size: 32px;
}
.heading span {
  color: #7b879a;
}
.panel {
  border: 1px solid #e4eaf3;
  border-radius: 16px;
  background: white;
}
.search {
  display: flex;
  gap: 12px;
  padding: 18px;
}
.search .el-input {
  max-width: 340px;
}
.table-panel {
  margin-top: 18px;
  padding: 20px;
}
.el-pagination {
  justify-content: flex-end;
  margin-top: 20px;
}
</style>
