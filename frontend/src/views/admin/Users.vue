<template>
  <div>
    <div class="header">
      <h2>用户管理</h2>
      <div>
        <el-select v-model="filterRole" placeholder="按角色筛选" clearable
                   style="width: 140px; margin-right: 12px" @change="load">
          <el-option label="学生" value="student" />
          <el-option label="教师" value="teacher" />
          <el-option label="管理员" value="admin" />
        </el-select>
        <el-button type="primary" @click="dialog = true">新建用户</el-button>
      </div>
    </div>

    <el-table :data="users" v-loading="loading" border style="margin-top: 16px">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="username" label="用户名/学号" />
      <el-table-column prop="name" label="姓名" />
      <el-table-column label="角色" width="120">
        <template #default="{ row }">
          <el-tag>{{ roleLabel(row.role) }}</el-tag>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialog" title="新建用户" width="480px">
      <el-form label-width="100px">
        <el-form-item label="用户名/学号">
          <el-input v-model="form.username" />
        </el-form-item>
        <el-form-item label="姓名">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role" style="width: 100%">
            <el-option label="学生" value="student" />
            <el-option label="教师" value="teacher" />
            <el-option label="管理员" value="admin" />
          </el-select>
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

const users = ref([])
const loading = ref(false)
const dialog = ref(false)
const filterRole = ref('')
const form = reactive({ username: '', name: '', password: '', role: 'student' })

const roleLabels = { student: '学生', teacher: '教师', admin: '管理员' }
const roleLabel = (r) => roleLabels[r] || r

async function load() {
  loading.value = true
  try {
    const data = await api.get('/admin/users', { params: { role: filterRole.value || undefined } })
    users.value = data.users
  } finally {
    loading.value = false
  }
}

async function onCreate() {
  if (!form.username || !form.name || !form.password) {
    ElMessage.warning('请填写完整信息')
    return
  }
  await api.post('/admin/users', { ...form })
  ElMessage.success('用户创建成功')
  dialog.value = false
  Object.assign(form, { username: '', name: '', password: '', role: 'student' })
  load()
}

onMounted(load)
</script>

<style scoped>
.header { display: flex; justify-content: space-between; align-items: center; }
</style>
