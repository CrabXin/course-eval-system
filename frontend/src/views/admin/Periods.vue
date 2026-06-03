<template>
  <div>
    <div class="header">
      <h2>问卷周期配置</h2>
      <el-button type="primary" @click="openDialog">新建问卷周期</el-button>
    </div>

    <el-table :data="questionnaires" v-loading="loading" border style="margin-top: 16px">
      <el-table-column prop="course_name" label="课程" />
      <el-table-column prop="semester" label="学期" width="110" />
      <el-table-column label="开放时间">
        <template #default="{ row }">{{ formatTime(row.open_time) }}</template>
      </el-table-column>
      <el-table-column label="截止时间">
        <template #default="{ row }">{{ formatTime(row.close_time) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="row.is_open ? 'success' : 'info'">
            {{ row.is_open ? '评价中' : '已关闭' }}
          </el-tag>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新建问卷周期 -->
    <el-dialog v-model="dialog" title="新建问卷周期" width="480px">
      <el-form label-width="100px">
        <el-form-item label="课程">
          <el-select v-model="form.course_id" placeholder="选择课程" style="width: 100%">
            <el-option v-for="c in courses" :key="c.id"
                       :label="`${c.name}（${c.semester}）`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="开放时间">
          <el-date-picker v-model="form.open_time" type="datetime" placeholder="选择开始时间" />
        </el-form-item>
        <el-form-item label="截止时间">
          <el-date-picker v-model="form.close_time" type="datetime" placeholder="选择截止时间" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" @click="onCreate">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../../api'

const questionnaires = ref([])
const courses = ref([])
const loading = ref(false)
const dialog = ref(false)
const form = reactive({ course_id: null, open_time: null, close_time: null })

function formatTime(iso) {
  return new Date(iso).toLocaleString('zh-CN')
}

async function load() {
  loading.value = true
  try {
    const data = await api.get('/admin/questionnaires')
    questionnaires.value = data.questionnaires
  } finally {
    loading.value = false
  }
}

async function openDialog() {
  // 拉取课程供下拉选择
  const data = await api.get('/admin/courses')
  courses.value = data.courses
  Object.assign(form, { course_id: null, open_time: null, close_time: null })
  dialog.value = true
}

async function onCreate() {
  if (!form.course_id || !form.open_time || !form.close_time) {
    ElMessage.warning('请填写完整信息')
    return
  }
  // Date -> ISO（去掉时区，后端用 fromisoformat 解析）
  const toIso = (d) => new Date(d).toISOString().slice(0, 19)
  await api.post('/admin/questionnaire', {
    course_id: form.course_id,
    open_time: toIso(form.open_time),
    close_time: toIso(form.close_time),
    is_active: true,
  })
  ElMessage.success('创建成功')
  dialog.value = false
  load()
}

onMounted(load)
</script>

<style scoped>
.header { display: flex; justify-content: space-between; align-items: center; }
</style>
