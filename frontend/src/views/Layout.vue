<template>
  <el-container style="height: 100vh">
    <!-- 顶部栏 -->
    <el-header class="header">
      <span class="logo">📊 高校课程评价系统</span>
      <div class="right">
        <span class="welcome">{{ user?.name }}（{{ roleLabel }}）</span>
        <el-button link type="primary" @click="onLogout">退出登录</el-button>
      </div>
    </el-header>

    <el-container>
      <!-- 侧边菜单：根据角色动态生成 -->
      <el-aside width="200px" class="aside">
        <el-menu :default-active="$route.path" router>
          <el-menu-item v-for="m in menus" :key="m.path" :index="m.path">
            <el-icon><component :is="m.icon" /></el-icon>
            <span>{{ m.label }}</span>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <!-- 内容区 -->
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { Document, DataAnalysis, User, Setting, List, Calendar } from '@element-plus/icons-vue'
import { useUserStore } from '../store/user'

const router = useRouter()
const userStore = useUserStore()
const user = computed(() => userStore.user)

const roleLabels = { student: '学生', teacher: '教师', admin: '管理员' }
const roleLabel = computed(() => roleLabels[user.value?.role] || '')

// 各角色菜单
const menuMap = {
  student: [
    { path: '/student/courses', label: '选修课列表', icon: Document },
    { path: '/student/records', label: '我的评价记录', icon: List },
  ],
  teacher: [
    // 数据看板从「我的课程」中点选具体课程进入（需携带 courseId）
    { path: '/teacher/courses', label: '我的课程', icon: Document },
  ],
  admin: [
    { path: '/admin/periods', label: '评价周期', icon: Calendar },
    { path: '/admin/users', label: '用户管理', icon: User },
    { path: '/admin/analysis', label: 'AI分析/导出', icon: DataAnalysis },
  ],
}
const menus = computed(() => menuMap[user.value?.role] || [])

function onLogout() {
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border-bottom: 1px solid #e6e6e6;
}
.logo { font-size: 18px; font-weight: bold; color: #409eff; }
.right { display: flex; align-items: center; gap: 16px; }
.welcome { color: #606266; font-size: 14px; }
.aside { background: #fff; border-right: 1px solid #e6e6e6; }
</style>
