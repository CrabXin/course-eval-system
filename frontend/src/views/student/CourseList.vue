<template>
  <div>
    <h2>本学期选修课</h2>
    <el-table :data="courses" v-loading="loading" border style="margin-top: 16px">
      <el-table-column prop="name" label="课程名称" />
      <el-table-column prop="teacher_name" label="授课教师" width="120" />
      <el-table-column prop="semester" label="学期" width="120" />
      <el-table-column label="评价状态" width="120">
        <template #default="{ row }">
          <el-tag v-if="row.evaluated" type="success">已评价</el-tag>
          <el-tag v-else-if="!row.questionnaire_id || !row.is_open" type="info">未开放</el-tag>
          <el-tag v-else type="warning">待评价</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140">
        <template #default="{ row }">
          <el-button
            v-if="row.questionnaire_id && row.is_open && !row.evaluated"
            type="primary" size="small" @click="goEvaluate(row)">去评价</el-button>
          <span v-else-if="row.evaluated" style="color: #909399">已完成</span>
          <span v-else style="color: #c0c4cc">—</span>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../../api'

const router = useRouter()
const courses = ref([])
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const data = await api.get('/student/courses')
    courses.value = data.courses
  } finally {
    loading.value = false
  }
}

// 携带 questionnaire_id 进入评价表单；课程名通过 query 传递用于展示
function goEvaluate(row) {
  router.push({
    path: `/student/evaluate/${row.questionnaire_id}`,
    query: { name: row.name },
  })
}

onMounted(load)
</script>
