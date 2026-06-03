<template>
  <div>
    <h2>我的评价记录</h2>
    <el-empty v-if="!loading && records.length === 0" description="暂无评价记录" />
    <el-card v-for="r in records" :key="r.id" style="margin-top: 16px">
      <template #header>
        <div class="card-header">
          <span class="course-name">{{ r.course_name }}<el-tag size="small" style="margin-left:8px">{{ r.semester }}</el-tag></span>
          <span class="time">{{ formatTime(r.submitted_at) }}</span>
        </div>
      </template>
      <el-descriptions :column="5" border>
        <el-descriptions-item label="教学方法">{{ r.scores.teaching_method }} 分</el-descriptions-item>
        <el-descriptions-item label="课程内容">{{ r.scores.course_content }} 分</el-descriptions-item>
        <el-descriptions-item label="作业合理性">{{ r.scores.homework }} 分</el-descriptions-item>
        <el-descriptions-item label="互动质量">{{ r.scores.interaction }} 分</el-descriptions-item>
        <el-descriptions-item label="总体满意度">{{ r.scores.overall }} 分</el-descriptions-item>
      </el-descriptions>
      <p v-if="r.comment" class="comment">评语：{{ r.comment }}</p>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../../api'

const records = ref([])
const loading = ref(false)

function formatTime(iso) {
  return new Date(iso).toLocaleString('zh-CN')
}

async function load() {
  loading.value = true
  try {
    const data = await api.get('/student/submissions')
    records.value = data.submissions
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.card-header { display: flex; justify-content: space-between; align-items: center; }
.course-name { font-weight: bold; }
.time { color: #909399; font-size: 13px; }
.comment { margin-top: 12px; color: #606266; }
</style>
