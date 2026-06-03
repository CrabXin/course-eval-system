<template>
  <div>
    <h2>我的课程</h2>
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col v-for="c in courses" :key="c.id" :xs="24" :sm="12" :md="8">
        <el-card shadow="hover" class="course-card">
          <h3 class="title">{{ c.name }}</h3>
          <p class="meta">学期：{{ c.semester }}</p>
          <p class="count">已收到 <b>{{ c.response_count }}</b> 份评价</p>
          <!-- 点击进入该课程的数据看板，携带 courseId -->
          <el-button type="primary" :icon="DataAnalysis" @click="goDashboard(c.id)">
            数据看板
          </el-button>
        </el-card>
      </el-col>
    </el-row>
    <el-empty v-if="!loading && courses.length === 0" description="暂无授课课程" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { DataAnalysis } from '@element-plus/icons-vue'
import api from '../../api'

const router = useRouter()
const courses = ref([])
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const data = await api.get('/teacher/courses')
    courses.value = data.courses
  } finally {
    loading.value = false
  }
}

// 跳转到对应课程的数据看板
function goDashboard(courseId) {
  router.push(`/teacher/dashboard/${courseId}`)
}

onMounted(load)
</script>

<style scoped>
.course-card { margin-bottom: 16px; }
.title { margin: 0 0 8px; color: #2d3748; }
.meta { color: #909399; font-size: 13px; margin: 4px 0; }
.count { color: #606266; margin: 12px 0; }
</style>
