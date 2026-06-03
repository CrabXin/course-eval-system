<template>
  <div class="login-wrap">
    <el-card class="login-card">
      <h2 class="title">高校课程评价系统</h2>
      <el-form :model="form" @submit.prevent="onLogin">
        <el-form-item>
          <el-input v-model="form.username" placeholder="用户名 / 学号" size="large">
            <template #prefix><el-icon><User /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-input v-model="form.password" type="password" placeholder="密码"
                    size="large" show-password @keyup.enter="onLogin">
            <template #prefix><el-icon><Lock /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-button type="primary" size="large" style="width: 100%"
                   :loading="loading" @click="onLogin">登录</el-button>
      </el-form>
      <p class="tip">演示账号：admin / teacher1 / student1（密码 123456）</p>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useUserStore } from '../store/user'

const router = useRouter()
const userStore = useUserStore()
const form = reactive({ username: '', password: '' })
const loading = ref(false)

async function onLogin() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    const user = await userStore.login(form.username, form.password)
    ElMessage.success('登录成功')
    // 按角色跳转到对应主页
    router.push(`/${user.role}`)
  } catch (e) {
    // 错误已在 api 拦截器中统一提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-wrap {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #409eff 0%, #2c5fb3 100%);
}
.login-card { width: 380px; padding: 20px; }
.title { text-align: center; color: #303133; margin-bottom: 24px; }
.tip { text-align: center; color: #909399; font-size: 12px; margin-top: 16px; }
</style>
