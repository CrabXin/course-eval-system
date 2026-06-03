<template>
  <div class="dashboard" v-loading="loading">
    <!-- ======================= 顶部概览卡片 ======================= -->
    <div class="overview">
      <div class="ov-card ov-primary">
        <div class="ov-label">课程名称</div>
        <div class="ov-course">{{ data.course_name }}</div>
        <div class="ov-sub">教学质量评价看板</div>
      </div>

      <div class="ov-card">
        <div class="ov-label">总评价人数</div>
        <div class="ov-number">{{ data.total_responses }}</div>
        <div class="ov-sub">份有效评价</div>
      </div>

      <div class="ov-card">
        <div class="ov-label">总体满意度</div>
        <div class="ov-number ov-score" :style="{ color: scoreColor(data.dimensions.overall) }">
          {{ data.dimensions.overall.toFixed(1) }}
          <span class="ov-unit">/ 5.0</span>
        </div>
        <el-rate :model-value="data.dimensions.overall" disabled allow-half size="small" />
      </div>
    </div>

    <!-- ======================= 主体图表区 ======================= -->
    <div class="grid">
      <!-- 左：维度雷达图 -->
      <el-card class="panel panel-radar" shadow="never">
        <template #header><span class="panel-title">五维度评分</span></template>
        <div ref="radarRef" class="chart"></div>
      </el-card>

      <!-- 右上：情感分布饼图 -->
      <el-card class="panel panel-pie" shadow="never">
        <template #header><span class="panel-title">评语情感分布</span></template>
        <div ref="pieRef" class="chart"></div>
      </el-card>

      <!-- 右下：历史趋势折线图 -->
      <el-card class="panel panel-trend" shadow="never">
        <template #header><span class="panel-title">总体满意度趋势</span></template>
        <div ref="trendRef" class="chart"></div>
      </el-card>
    </div>

    <!-- ======================= 底部关键词标签云 ======================= -->
    <el-card class="panel panel-keywords" shadow="never">
      <template #header><span class="panel-title">高频关键词</span></template>
      <div class="cloud">
        <span
          v-for="(kw, i) in keywordCloud"
          :key="kw.text"
          class="tag"
          :style="tagStyle(kw, i)"
        >{{ kw.text }}</span>
        <el-empty v-if="keywordCloud.length === 0" description="暂无关键词" :image-size="60" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'

/**
 * 教师数据看板
 * 可通过 props.courseId 指定课程；组件会尝试请求后端，
 * 请求失败时自动回退到内置 mock 数据，保证页面始终可渲染。
 */
const props = defineProps({
  courseId: { type: [Number, String], default: null },
})

// ---------- 内置 mock 数据（与 API 契约一致，便于独立演示） ----------
const MOCK_DATA = {
  course_name: '数据结构',
  total_responses: 42,
  dimensions: {
    teaching_method: 4.2,
    course_content: 3.8,
    homework: 4.0,
    interaction: 3.5,
    overall: 4.1,
  },
  sentiment: { positive: 28, neutral: 10, negative: 4 },
  keywords: ['讲解清晰', '作业多', '互动少', '内容充实', '考试难'],
  trend: [
    { semester: '2023春', overall: 3.6 },
    { semester: '2023秋', overall: 3.9 },
    { semester: '2024春', overall: 4.1 },
  ],
}

// 维度英文 key -> 中文标签
const DIM_LABELS = {
  teaching_method: '教学方法',
  course_content: '课程内容',
  homework: '作业合理性',
  interaction: '互动质量',
  overall: '总体满意度',
}

// 专业配色（教务/教育场景：稳重蓝 + 辅助色）
const THEME = {
  primary: '#2b6cb0',
  radarLine: '#2b6cb0',
  radarArea: 'rgba(43,108,176,0.25)',
  positive: '#38a169', // 绿
  neutral: '#dd9b3b', // 琥珀
  negative: '#e05252', // 红
  trend: '#3182ce',
}

const loading = ref(false)
const data = reactive(structuredClone(MOCK_DATA))

// ---------- DOM 引用 ----------
const radarRef = ref()
const pieRef = ref()
const trendRef = ref()

// ECharts 实例，便于 resize / 销毁
let radarChart = null
let pieChart = null
let trendChart = null

// ====================================================================
// 数据加载（尝试后端，失败回退 mock）
// ====================================================================
async function loadData() {
  if (!props.courseId) return // 无 courseId 直接用 mock
  loading.value = true
  try {
    // 与项目内 axios 封装解耦：动态导入，缺失时忽略
    const { default: api } = await import('../../api')
    const res = await api.get(`/teacher/dashboard/${props.courseId}`)
    Object.assign(data, res)
  } catch (e) {
    // 静默回退到 mock，便于独立演示
    console.warn('[Dashboard] 接口不可用，使用 mock 数据', e)
  } finally {
    loading.value = false
  }
}

// ====================================================================
// 关键词标签云：API 只给有序数组（无频次），
// 按出现顺序推断热度（越靠前频次越高），映射到字号与颜色深浅。
// ====================================================================
const keywordCloud = computed(() => {
  const list = data.keywords || []
  const n = list.length
  return list.map((text, i) => ({
    text,
    // weight ∈ (0,1]，第一个最大
    weight: n > 1 ? (n - i) / n : 1,
  }))
})

function tagStyle(kw, i) {
  // 字号 14~34px
  const fontSize = 14 + Math.round(kw.weight * 20)
  // 多色轮转，保持专业感
  const palette = ['#2b6cb0', '#2c7a7b', '#6b46c1', '#b7791f', '#c05621', '#2f855a']
  const color = palette[i % palette.length]
  return {
    fontSize: `${fontSize}px`,
    color,
    // 越热的词背景越明显
    background: `${color}14`,
    fontWeight: kw.weight > 0.66 ? 700 : 500,
  }
}

// 满意度分数 -> 颜色（红黄绿渐变）
function scoreColor(score) {
  if (score >= 4) return THEME.positive
  if (score >= 3) return THEME.neutral
  return THEME.negative
}

// ====================================================================
// 图表渲染
// ====================================================================
function renderRadar() {
  radarChart = echarts.init(radarRef.value)
  const keys = ['teaching_method', 'course_content', 'homework', 'interaction', 'overall']
  radarChart.setOption({
    tooltip: {},
    radar: {
      indicator: keys.map((k) => ({ name: DIM_LABELS[k], max: 5 })),
      radius: '65%',
      splitNumber: 5,
      axisName: { color: '#4a5568', fontSize: 13 },
      splitLine: { lineStyle: { color: '#e2e8f0' } },
      splitArea: { areaStyle: { color: ['#fff', '#f7fafc'] } },
      axisLine: { lineStyle: { color: '#e2e8f0' } },
    },
    series: [{
      type: 'radar',
      symbol: 'circle',
      symbolSize: 6,
      lineStyle: { color: THEME.radarLine, width: 2 },
      areaStyle: { color: THEME.radarArea },
      itemStyle: { color: THEME.radarLine },
      data: [{ value: keys.map((k) => data.dimensions[k]), name: '各维度评分' }],
    }],
  })
}

function renderPie() {
  pieChart = echarts.init(pieRef.value)
  const s = data.sentiment || {}
  pieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c}人 ({d}%)' },
    legend: { bottom: 0, icon: 'circle' },
    series: [{
      type: 'pie',
      radius: ['45%', '70%'],
      center: ['50%', '45%'],
      avoidLabelOverlap: true,
      itemStyle: { borderColor: '#fff', borderWidth: 2 },
      label: { formatter: '{b}\n{d}%', fontSize: 12 },
      data: [
        { name: '正面', value: s.positive || 0, itemStyle: { color: THEME.positive } },
        { name: '中性', value: s.neutral || 0, itemStyle: { color: THEME.neutral } },
        { name: '负面', value: s.negative || 0, itemStyle: { color: THEME.negative } },
      ],
    }],
  })
}

function renderTrend() {
  trendChart = echarts.init(trendRef.value)
  const t = data.trend || []
  trendChart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 20, top: 30, bottom: 30 },
    xAxis: {
      type: 'category',
      data: t.map((d) => d.semester),
      axisLine: { lineStyle: { color: '#cbd5e0' } },
      axisLabel: { color: '#4a5568' },
    },
    yAxis: {
      type: 'value', min: 0, max: 5,
      splitLine: { lineStyle: { color: '#edf2f7' } },
      axisLabel: { color: '#4a5568' },
    },
    series: [{
      type: 'line',
      smooth: true,
      symbolSize: 8,
      data: t.map((d) => d.overall),
      lineStyle: { color: THEME.trend, width: 3 },
      itemStyle: { color: THEME.trend },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(49,130,206,0.30)' },
          { offset: 1, color: 'rgba(49,130,206,0.02)' },
        ]),
      },
      label: { show: true, position: 'top', color: THEME.trend, fontWeight: 600 },
    }],
  })
}

function renderAll() {
  renderRadar()
  renderPie()
  renderTrend()
}

// 响应式：窗口尺寸变化时重绘
function handleResize() {
  radarChart?.resize()
  pieChart?.resize()
  trendChart?.resize()
}

onMounted(async () => {
  await loadData()
  await nextTick()
  renderAll()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  radarChart?.dispose()
  pieChart?.dispose()
  trendChart?.dispose()
})
</script>

<style scoped>
.dashboard {
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
}

/* ---------------- 顶部概览 ---------------- */
.overview {
  display: grid;
  grid-template-columns: 1.4fr 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}
.ov-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  border: 1px solid #edf2f7;
}
.ov-primary {
  background: linear-gradient(135deg, #2b6cb0 0%, #1a4d8f 100%);
  color: #fff;
  border: none;
}
.ov-label { font-size: 13px; opacity: 0.85; margin-bottom: 8px; }
.ov-primary .ov-label { color: #cfe3f7; }
.ov-course { font-size: 28px; font-weight: 700; line-height: 1.2; }
.ov-sub { font-size: 12px; color: #a0aec0; margin-top: 6px; }
.ov-primary .ov-sub { color: #cfe3f7; }
.ov-number { font-size: 40px; font-weight: 700; color: #2d3748; line-height: 1.1; }
.ov-score { display: flex; align-items: baseline; gap: 6px; }
.ov-unit { font-size: 16px; color: #a0aec0; font-weight: 500; }

/* ---------------- 主体网格 ---------------- */
.grid {
  display: grid;
  grid-template-columns: 1.1fr 1fr;
  grid-template-rows: auto auto;
  gap: 16px;
  margin-bottom: 16px;
}
.panel {
  border-radius: 12px;
  border: 1px solid #edf2f7;
}
.panel-title { font-weight: 600; color: #2d3748; }
/* 雷达图占左侧整列（跨两行） */
.panel-radar { grid-row: 1 / 3; grid-column: 1; }
.panel-pie { grid-row: 1; grid-column: 2; }
.panel-trend { grid-row: 2; grid-column: 2; }
.chart { width: 100%; height: 300px; }
.panel-radar .chart { height: 100%; min-height: 420px; }

/* ---------------- 关键词标签云 ---------------- */
.cloud {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 14px;
  align-items: center;
  padding: 10px 4px;
}
.tag {
  display: inline-block;
  padding: 6px 14px;
  border-radius: 18px;
  line-height: 1.2;
  transition: transform 0.15s ease;
  cursor: default;
}
.tag:hover { transform: scale(1.08); }

/* ---------------- 响应式：平板 ---------------- */
@media (max-width: 992px) {
  .overview { grid-template-columns: 1fr 1fr; }
  .ov-primary { grid-column: 1 / 3; }
  .grid {
    grid-template-columns: 1fr;
    grid-template-rows: auto;
  }
  .panel-radar { grid-row: auto; grid-column: auto; }
  .panel-pie { grid-row: auto; grid-column: auto; }
  .panel-trend { grid-row: auto; grid-column: auto; }
  .panel-radar .chart { min-height: 340px; }
}

/* ---------------- 响应式：手机 ---------------- */
@media (max-width: 576px) {
  .dashboard { padding: 12px; }
  .overview { grid-template-columns: 1fr; }
  .ov-primary { grid-column: auto; }
  .ov-course { font-size: 24px; }
  .ov-number { font-size: 32px; }
  .chart { height: 260px; }
}
</style>
