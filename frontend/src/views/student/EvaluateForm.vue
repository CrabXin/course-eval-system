<template>
  <div>
    <el-page-header :content="`课程评价${courseName ? ' - ' + courseName : ''}`" @back="router.back()" />
    <el-alert type="warning" :closable="false" style="margin: 16px 0"
              title="温馨提示：评价完全匿名，系统不会记录您的身份；每门课只能评价一次，提交后不可修改。" />

    <el-card>
      <el-form label-width="120px" :model="form">
        <!-- 5 个维度评分 -->
        <el-form-item v-for="dim in dimensions" :key="dim.key" :label="dim.label">
          <el-rate v-model="form.scores[dim.key]" :max="5" show-score />
        </el-form-item>

        <!-- 文字评语 -->
        <el-form-item label="文字评语">
          <el-input v-model="form.comment" type="textarea" :rows="4"
                    maxlength="500" show-word-limit
                    placeholder="请输入您对本课程的建议或意见（选填）" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="onSubmit">提交评价</el-button>
          <el-button @click="router.back()">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../../api'

const route = useRoute()
const router = useRouter()
// 路由参数即为问卷 id（v2 后端按 questionnaire_id 提交）
const questionnaireId = Number(route.params.questionnaireId)
const courseName = route.query.name || ''
const submitting = ref(false)

// 5 个维度（key 与 v2 后端字段一一对应）
const dimensions = [
  { key: 'teaching_method', label: '教学方法' },
  { key: 'course_content', label: '课程内容' },
  { key: 'homework', label: '作业合理性' },
  { key: 'interaction', label: '互动质量' },
  { key: 'overall', label: '总体满意度' },
]

const form = reactive({
  scores: {
    teaching_method: 0, course_content: 0, homework: 0, interaction: 0, overall: 0,
  },
  comment: '',
})

async function onSubmit() {
  for (const dim of dimensions) {
    if (!form.scores[dim.key]) {
      ElMessage.warning(`请为「${dim.label}」打分`)
      return
    }
  }

  try {
    await ElMessageBox.confirm('提交后将无法修改，确认提交？', '确认', {
      confirmButtonText: '确认提交', cancelButtonText: '再想想', type: 'warning',
    })
  } catch {
    return
  }

  submitting.value = true
  try {
    // v2 提交格式：维度分数与 questionnaire_id 平铺在请求体中
    await api.post('/student/submit', {
      questionnaire_id: questionnaireId,
      ...form.scores,
      comment: form.comment,
    })
    ElMessage.success('评价提交成功，感谢您的反馈！')
    router.push('/student/courses')
  } catch (e) {
    // 错误已由 api 拦截器统一提示
  } finally {
    submitting.value = false
  }
}
</script>
