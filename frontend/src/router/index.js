/**
 * 路由配置 + 全局守卫
 * 根据登录状态与角色控制页面访问。
 */
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/login' },
  {
    path: '/login',
    component: () => import('../views/Login.vue'),
  },
  // ---------- 学生 ----------
  {
    path: '/student',
    component: () => import('../views/Layout.vue'),
    meta: { role: 'student' },
    children: [
      { path: '', redirect: '/student/courses' },
      { path: 'courses', component: () => import('../views/student/CourseList.vue') },
      { path: 'evaluate/:questionnaireId', component: () => import('../views/student/EvaluateForm.vue') },
      { path: 'records', component: () => import('../views/student/MyRecords.vue') },
    ],
  },
  // ---------- 教师 ----------
  {
    path: '/teacher',
    component: () => import('../views/Layout.vue'),
    meta: { role: 'teacher' },
    children: [
      { path: '', redirect: '/teacher/courses' },
      { path: 'courses', component: () => import('../views/teacher/CourseList.vue') },
      { path: 'report/:courseId', component: () => import('../views/teacher/Report.vue') },
      // props: true 让路由参数 :courseId 直接作为组件 prop 注入 Dashboard
      { path: 'dashboard/:courseId?', component: () => import('../views/teacher/Dashboard.vue'), props: true },
    ],
  },
  // ---------- 管理员 ----------
  {
    path: '/admin',
    component: () => import('../views/Layout.vue'),
    meta: { role: 'admin' },
    children: [
      { path: '', redirect: '/admin/periods' },
      { path: 'periods', component: () => import('../views/admin/Periods.vue') },
      { path: 'users', component: () => import('../views/admin/Users.vue') },
      { path: 'analysis', component: () => import('../views/admin/Analysis.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 全局前置守卫：鉴权 + 角色校验
router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  const user = JSON.parse(localStorage.getItem('user') || 'null')

  if (to.path === '/login') return true

  // 未登录 -> 去登录
  if (!token) return '/login'

  // 角色不匹配 -> 回到自己的首页
  const need = to.meta.role
  if (need && user?.role !== need) {
    return `/${user?.role || 'login'}`
  }
  return true
})

export default router
