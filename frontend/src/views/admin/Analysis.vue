<template>
  <div>
    <h2>AI 情感分析 / 报表导出</h2>

    <el-card style="margin-top: 16px">
      <template #header>选择课程</template>
      <el-select v-model="courseId" placeholder="选择课程（导出时必选；情感分析留空=全部）"
                 clearable style="width: 360px">
        <el-option v-for="c in courses" :key="c.id"
                   :label="`${c.name}（${c.semester}） · ${c.response_count}份`" :value="c.id" />
      </el-select>
    </el-card>

    <el-card style="margin-top: 16px">
      <template #header>AI 情感分析</template>
      <p class="desc">
        对尚未分析的文字评语，调用本地 Ollama（qwen:7b）批量做情感分类（正面/中性/负面）。
        选了课程则只分析该课程，留空则分析全部。结果用于教师端「情感分布」。
      </p>
      <el-button type="primary" :loading="analyzing" @click="onAnalyze">
        {{ analyzing ? '分析中，请稍候…' : '开始批量分析' }}
      </el-button>
      <el-alert v-if="analyzeResult" :title="analyzeResult" type="success"
                :closable="false" style="margin-top: 12px" />
    </el-card>

    <el-card style="margin-top: 16px">
      <template #header>报表导出</template>
      <p class="desc">导出所选课程的评价数据为 Excel（匿名，不含学生身份信息）。</p>
      <el-button type="success" :disabled="!courseId" @click="onExport">导出 Excel</el-button>
      <span v-if="!courseId" class="hint">请先在上方选择课程</span>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../../api'

const courses = ref([])
const courseId = ref(null)
const analyzing = ref(false)
const analyzeResult = ref('')

async function loadCourses() {
  const data = await api.get('/admin/courses')
  courses.value = data.courses
}

async function onAnalyze() {
  analyzing.value = true
  analyzeResult.value = ''
  try {
    // 留空 course_id 则后端分析全部
    const body = courseId.value ? { course_id: courseId.value } : {}
    const data = await api.post('/admin/analyze-sentiment', body)
    analyzeResult.value = `${data.msg}：检出待分析 ${data.pending} 条，成功分析 ${data.analyzed} 条`
    ElMessage.success('分析完成')
  } catch (e) {
    // 统一提示
  } finally {
    analyzing.value = false
  }
}

// 导出需携带 token，用 fetch 拿 blob 再触发下载
async function onExport() {
  const token = localStorage.getItem('token')
  const resp = await fetch(`/api/admin/export/${courseId.value}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!resp.ok) {
    ElMessage.error('导出失败')
    return
  }
  const blob = await resp.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `course_${courseId.value}_report.xlsx`
  a.click()
  URL.revokeObjectURL(url)
}

onMounted(loadCourses)
</script>

<style scoped>
.desc { color: #606266; margin-bottom: 16px; line-height: 1.6; }
.hint { color: #c0c4cc; margin-left: 12px; font-size: 13px; }
</style>
