<template>
  <div v-loading="loading">
    <el-page-header :content="`${report.course?.name || ''} - 评价报表`" @back="router.back()" />

    <!-- 概览 -->
    <el-row :gutter="16" style="margin: 16px 0">
      <el-col :span="12">
        <el-statistic title="评价份数" :value="report.summary?.count || 0" />
      </el-col>
      <el-col :span="12">
        <el-statistic title="总体平均分" :value="report.summary?.overall_avg || 0" :precision="2" />
      </el-col>
    </el-row>

    <el-empty v-if="!loading && (report.summary?.count || 0) === 0" description="暂无评价数据" />

    <template v-else>
      <el-row :gutter="16">
        <!-- 雷达图：各维度平均分 -->
        <el-col :span="12">
          <el-card header="各维度平均分（雷达图）">
            <div ref="radarRef" class="chart"></div>
          </el-card>
        </el-col>
        <!-- 折线图：总分趋势 -->
        <el-col :span="12">
          <el-card header="总分趋势（折线图）">
            <div ref="trendRef" class="chart"></div>
          </el-card>
        </el-col>
      </el-row>

      <el-row :gutter="16" style="margin-top: 16px">
        <!-- 词云：评语关键词 -->
        <el-col :span="12">
          <el-card header="评语关键词（词云）">
            <div ref="wordRef" class="chart"></div>
          </el-card>
        </el-col>
        <!-- 饼图：情感分布 -->
        <el-col :span="12">
          <el-card header="情感分布（饼图）">
            <div ref="sentimentRef" class="chart"></div>
          </el-card>
        </el-col>
      </el-row>
    </template>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as echarts from 'echarts'
import 'echarts-wordcloud' // 注册词云图类型
import api from '../../api'

const route = useRoute()
const router = useRouter()
const courseId = Number(route.params.courseId)

const loading = ref(false)
const report = reactive({ course: null, summary: {}, radar: [], trend: [], wordcloud: [], sentiment: [] })

const radarRef = ref()
const trendRef = ref()
const wordRef = ref()
const sentimentRef = ref()

async function load() {
  loading.value = true
  try {
    const data = await api.get(`/teacher/courses/${courseId}/report`)
    Object.assign(report, data)
    await nextTick()
    if ((report.summary?.count || 0) > 0) {
      renderRadar()
      renderTrend()
      renderWordcloud()
      renderSentiment()
    }
  } finally {
    loading.value = false
  }
}

// 1. 雷达图
function renderRadar() {
  const chart = echarts.init(radarRef.value)
  chart.setOption({
    tooltip: {},
    radar: {
      indicator: report.radar.map((d) => ({ name: d.dimension, max: 5 })),
    },
    series: [{
      type: 'radar',
      areaStyle: { opacity: 0.3 },
      data: [{ value: report.radar.map((d) => d.score), name: '平均分' }],
    }],
  })
}

// 2. 折线图
function renderTrend() {
  const chart = echarts.init(trendRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: report.trend.map((d) => d.date) },
    yAxis: { type: 'value', min: 0, max: 5, name: '平均分' },
    series: [{
      type: 'line', smooth: true, areaStyle: {},
      data: report.trend.map((d) => d.avg),
    }],
  })
}

// 3. 词云
function renderWordcloud() {
  const chart = echarts.init(wordRef.value)
  chart.setOption({
    tooltip: {},
    series: [{
      type: 'wordCloud',
      gridSize: 8,
      sizeRange: [14, 50],
      rotationRange: [-45, 45],
      textStyle: {
        color: () => `rgb(${[
          Math.round(60 + Math.random() * 140),
          Math.round(80 + Math.random() * 120),
          Math.round(160 + Math.random() * 80),
        ].join(',')})`,
      },
      data: report.wordcloud, // [{ name, value }]
    }],
  })
}

// 4. 情感分布饼图
function renderSentiment() {
  const chart = echarts.init(sentimentRef.value)
  const colorMap = { 正面: '#67c23a', 中性: '#909399', 负面: '#f56c6c', 未分析: '#dcdfe6' }
  chart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0 },
    series: [{
      type: 'pie',
      radius: ['40%', '65%'],
      data: report.sentiment.map((s) => ({
        ...s, itemStyle: { color: colorMap[s.name] },
      })),
    }],
  })
}

onMounted(load)
</script>

<style scoped>
.chart { height: 320px; width: 100%; }
</style>
