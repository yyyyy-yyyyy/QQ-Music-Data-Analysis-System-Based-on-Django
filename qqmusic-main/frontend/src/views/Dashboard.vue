<template>
  <div class="dashboard-container">
    <!-- 顶部 -->
    <div class="header">
      <h2>QQ 音乐数据采集平台</h2>
      <div class="user-info">
        <span>{{ username }}</span>
        <el-button type="danger" size="small" @click="handleLogout">退出</el-button>
      </div>
    </div>

    <!-- 状态提示 -->
    <el-alert
      v-if="!hasData"
      title="暂无数据"
      description="请先点击「采集榜单」按钮采集 QQ 音乐榜单数据，然后再进行分析和查看图表"
      type="info"
      show-icon
      class="status-alert"
      :closable="false"
    />

    <!-- 操作区 -->
    <div class="actions">
      <el-button type="success" @click="showCollectDialog = true">采集榜单</el-button>
      <el-button type="info" @click="showCommentDialog = true">采集评论</el-button>
      <el-button type="primary" @click="loadAnalysisData" :loading="analysisLoading">数据分析</el-button>
    </div>

    <!-- 主 Tab -->
    <el-tabs v-model="activeTab" type="border-card" @tab-change="handleTabChange">

      <!-- 1. 榜单数据 Tab -->
      <el-tab-pane label="榜单数据" name="ranking">
        <el-tabs v-model="rankingType" class="inner-tabs">
          <el-tab-pane v-for="(name, key) in RANKING_NAMES" :key="key" :label="name" :name="key">
            <!-- 筛选栏 -->
            <div class="filter-bar" style="margin-bottom: 15px; display: flex; justify-content: space-between; align-items: center;">
              <el-form :inline="true" size="default">
                <el-form-item label="歌手">
                  <el-input v-model="rankingForm.singer_name" placeholder="输入歌手姓名" clearable style="width: 150px" />
                </el-form-item>
                <el-form-item label="歌曲">
                  <el-input v-model="rankingForm.song_name" placeholder="输入歌曲名称" clearable style="width: 150px" />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="filterRanking">查询</el-button>
                  <el-button @click="resetRankingFilter">重置</el-button>
                </el-form-item>
              </el-form>
              <el-button :icon="Refresh" @click="refreshRanking(key)">刷新</el-button>
            </div>
            <el-empty v-if="rankingData[key].list.length === 0 && !rankingLoading" description="暂无数据，请先采集榜单" />
            <el-table :data="getFilteredRankingData(key)" stripe v-loading="rankingLoading" size="default">
              <el-table-column type="index" :index="getRankingIndex" label="排名" width="60" align="center" />
              <el-table-column prop="song_id" label="歌曲 ID" width="120" />
              <el-table-column prop="song_name" label="歌曲名称" min-width="120" show-overflow-tooltip />
              <el-table-column prop="singer_name" label="歌手" width="180" />
              <el-table-column prop="album_name" label="专辑" min-width="100" show-overflow-tooltip />
              <el-table-column label="歌曲热度" width="180" align="right">
                <template #default="scope">{{ formatHotScore(scope.row.hot_score) }}</template>
              </el-table-column>
              <el-table-column label="收藏" width="140" align="right">
                <template #default="scope">{{ formatCount(scope.row.favorite_count) }}</template>
              </el-table-column>
              <el-table-column label="评论" width="140" align="right">
                <template #default="scope">{{ formatCount(scope.row.comment_count) }}</template>
              </el-table-column>
            </el-table>
            <div class="pagination" v-if="rankingData[key].list.length > 0 && !rankingForm.singer_name && !rankingForm.song_name">
              <el-pagination
                background
                layout="prev, pager, next"
                :current-page="rankingData[key].page"
                :page-size="10"
                :total="rankingData[key].total"
                @current-change="(p) => loadRanking(key, p)"
              />
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-tab-pane>

      <!-- 2. 歌手一览 Tab -->
      <el-tab-pane label="歌手一览" name="singer_list">
        <div class="singer-list-container">
          <!-- 搜索栏 -->
          <div class="filter-bar" style="margin-bottom: 15px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
            <div style="display: flex; gap: 10px; align-items: center; flex-wrap: wrap;">
              <el-input v-model="searchSingerName" placeholder="输入歌手姓名查找" clearable style="width: 200px" @keyup.enter="filterSingerByName">
                <template #append>
                  <el-button @click="filterSingerByName">搜索</el-button>
                </template>
              </el-input>
              <el-input v-model="searchSongId" placeholder="输入歌曲 ID 查找歌手" clearable style="width: 250px" @keyup.enter="searchSingerBySongId">
                <template #append>
                  <el-button @click="searchSingerBySongId">搜索</el-button>
                </template>
              </el-input>
              <el-button v-if="searchSingerName" @click="resetSingerSearch">重置</el-button>
            </div>
            <el-button :icon="Refresh" @click="refreshSingerList">刷新</el-button>
          </div>

          <el-table :data="filteredSingerList" stripe v-loading="singerListLoading" size="default">
            <el-table-column type="index" :index="getSingerIndex" label="排名" width="60" align="center" />
            <el-table-column label="歌手" width="200">
              <template #default="scope">
                <div class="singer-info">
                  <el-avatar v-if="scope.row.avatar" :src="scope.row.avatar" size="40" shape="circle" />
                  <el-avatar v-else icon="User" size="40" shape="circle" />
                  <div class="singer-name">{{ scope.row.singer_name }}</div>
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="other_name" label="别名" width="150" show-overflow-tooltip />
            <el-table-column label="粉丝数" width="120" align="right">
              <template #default="scope">{{ formatCount(scope.row.fans_count) }}</template>
            </el-table-column>
            <el-table-column label="歌曲数" width="100" align="center">
              <template #default="scope">{{ scope.row.song_count || '-' }}</template>
            </el-table-column>
            <el-table-column label="专辑数" width="100" align="center">
              <template #default="scope">{{ scope.row.album_count || '-' }}</template>
            </el-table-column>
            <el-table-column label="代表作" min-width="180" show-overflow-tooltip>
              <template #default="scope">
                <div class="representative-works">
                  <span v-if="scope.row.representative_works && scope.row.representative_works.length > 0">
                    <span v-for="(work, index) in scope.row.representative_works" :key="work.song_id">
                      {{ work.song_name }}<span v-if="index < scope.row.representative_works.length - 1"> / </span>
                    </span>
                  </span>
                  <span v-else class="no-data">-</span>
                </div>
              </template>
            </el-table-column>
            <el-table-column label="热度" width="150" align="right">
              <template #default="scope">
                <el-progress :percentage="Math.min(100, (scope.row.fans_count / 50000000) * 100)"
                             :stroke-width="8" :show-text="false"
                             :color="scope.row.fans_count >= 10000000 ? '#f56c6c' : scope.row.fans_count >= 1000000 ? '#e6a23c' : '#67c23a'" />
              </template>
            </el-table-column>
          </el-table>
          <div class="pagination" v-if="singerList.length > 0 && !searchSongId && !searchSingerName">
            <el-pagination
              background
              layout="prev, pager, next"
              :current-page="singerListForm.page"
              :page-size="singerListForm.page_size"
              :total="singerListTotal"
              @current-change="(p) => { singerListForm.page = p; loadLocalSingerList() }"
            />
          </div>
        </div>
      </el-tab-pane>

      <!-- 歌手详情对话框 -->
      <el-dialog v-model="showSingerDetailDialog" title="歌手详情" width="600px" :close-on-click-modal="false">
        <el-descriptions :column="2" border v-if="currentSingerDetail">
          <el-descriptions-item label="歌手">{{ currentSingerDetail.singer_name }}</el-descriptions-item>
          <el-descriptions-item label="别名">{{ currentSingerDetail.other_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="星座">{{ currentSingerDetail.constellation || '-' }}</el-descriptions-item>
          <el-descriptions-item label="粉丝数">{{ formatCount(currentSingerDetail.fans_count) }}</el-descriptions-item>
          <el-descriptions-item label="歌曲数">{{ currentSingerDetail.song_count || '-' }}</el-descriptions-item>
          <el-descriptions-item label="专辑数">{{ currentSingerDetail.album_count || '-' }}</el-descriptions-item>
          <el-descriptions-item label="MID">{{ currentSingerDetail.singer_mid }}</el-descriptions-item>
          <el-descriptions-item label="简介" :span="2">
            <div style="max-height: 200px; overflow-y: auto; white-space: pre-wrap;">
              {{ currentSingerDetail.description || '暂无简介' }}
            </div>
          </el-descriptions-item>
        </el-descriptions>
        <template #footer>
          <el-button @click="showSingerDetailDialog = false">关闭</el-button>
        </template>
      </el-dialog>

      <!-- 4. 评论管理 Tab -->
      <el-tab-pane label="评论管理" name="comments">
        <el-form :inline="true" style="display: flex; justify-content: space-between; align-items: center;">
          <div style="display: flex; gap: 10px;">
            <el-form-item label="歌曲 ID">
              <el-input v-model="commentForm.song_id" placeholder="输入歌曲 ID" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="loadSongComments">查询</el-button>
            </el-form-item>
            <el-form-item>
              <el-button type="success" @click="analyzeSongSentiment">分析情感</el-button>
            </el-form-item>
          </div>
          <el-button :icon="Refresh" @click="refreshComments">刷新</el-button>
        </el-form>
        <div class="song-name-header" v-if="currentSongName">
          <el-tag type="primary" size="large">歌曲：{{ currentSongName }}</el-tag>
        </div>
        <el-table :data="songComments" stripe v-loading="commentLoading">
          <el-table-column type="index" :index="getCommentIndex" label="序号" width="60" align="center" />
          <el-table-column prop="user_name" label="用户" width="120" />
          <el-table-column prop="content" label="评论内容" show-overflow-tooltip />
          <el-table-column label="情感" width="80">
            <template #default="scope">
              <el-tag v-if="scope.row.sentiment_label === 'positive'" type="success">正面</el-tag>
              <el-tag v-else-if="scope.row.sentiment_label === 'negative'" type="danger">负面</el-tag>
              <el-tag v-else-if="scope.row.sentiment_label === 'neutral'" type="info">中性</el-tag>
              <span v-else>-</span>
            </template>
          </el-table-column>
          <el-table-column prop="comment_time" label="时间" width="180">
            <template #default="scope">{{ formatTime(scope.row.comment_time) }}</template>
          </el-table-column>
          <el-table-column prop="like_count" label="点赞" width="80" />
        </el-table>
        <div class="pagination" v-if="commentTotal > 0">
          <el-pagination
            background
            layout="prev, pager, next"
            :current-page="commentForm.page"
            :page-size="commentForm.page_size"
            :total="commentTotal"
            @current-change="(p) => { commentForm.page = p; loadSongComments() }"
          />
        </div>
      </el-tab-pane>

      <!-- 5. 情感分析 Tab -->
      <el-tab-pane label="情感分析" name="sentiment">
        <div style="display: flex; justify-content: flex-end; margin-bottom: 10px;">
          <el-button :icon="Refresh" @click="refreshSentiment">刷新</el-button>
        </div>
        <el-empty v-if="!hasData" description="请先采集榜单数据和评论，然后执行情感分析" />
        <template v-else>
          <!-- 歌曲名称显示 -->
          <div class="song-name-header" v-if="currentSongName">
            <el-tag type="primary" size="large">歌曲：{{ currentSongName }}</el-tag>
          </div>
          <!-- 情感数据概览 -->
          <div class="sentiment-summary" v-if="currentSentimentData">
            <el-card shadow="hover" class="summary-card">
              <div class="summary-item">
                <el-statistic title="评论总数" :value="currentSentimentData.total_comments" />
              </div>
            </el-card>
            <el-card shadow="hover" class="summary-card">
              <div class="summary-item">
                <el-statistic title="正面评论" :value="currentSentimentData.positive_count" value-style="color: #67c23a" />
              </div>
            </el-card>
            <el-card shadow="hover" class="summary-card">
              <div class="summary-item">
                <el-statistic title="负面评论" :value="currentSentimentData.negative_count" value-style="color: #f56c6c" />
              </div>
            </el-card>
            <el-card shadow="hover" class="summary-card">
              <div class="summary-item">
                <el-statistic title="中性评论" :value="currentSentimentData.neutral_count" value-style="color: #909399" />
              </div>
            </el-card>
          </div>
          <!-- 情感雷达图 -->
          <el-card shadow="hover" class="summary-card sentiment-card">
            <div class="chart-header">
              <span class="chart-title"></span>
              <el-radio-group v-model="sentimentRadarType" size="small" @change="loadSentimentData">
                <el-radio-button label="normal">按评论数</el-radio-button>
                <el-radio-button label="weighted">按点赞加权</el-radio-button>
              </el-radio-group>
            </div>
            <div ref="sentimentChart" class="echart"></div>
          </el-card>
          <el-divider>评论词云</el-divider>
          <div class="wordcloud-wrapper">
            <el-card shadow="hover" class="summary-card">
              <div ref="wordCloudChart" class="echart"></div>
            </el-card>
          </div>
        </template>
      </el-tab-pane>

      <!-- 6. 数据分析 Tab -->
      <el-tab-pane label="数据分析" name="playcount">
        <el-empty v-if="!hasData" description="请先采集榜单数据并点击「数据分析」按钮加载图表数据" />
        <template v-else>
          <!-- 子 Tab 切换：图表和数据表 -->
          <el-tabs v-model="analysisSubTab" type="border-card" class="analysis-sub-tabs" @tab-change="handleAnalysisSubTabChange">
            <el-tab-pane label="热点趋势图" name="chart">
              <div ref="playCountChart" class="echart"></div>
            </el-tab-pane>
            <el-tab-pane label="歌手统计" name="singer_stats">
 
              <!-- 饼状图区域 -->
              <div class="chart-header">
                <span class="chart-title"></span>
                <el-radio-group v-model="singerPieChartType" size="small" @change="loadSingerPieChart">
                  <el-radio-button label="fans">粉丝数</el-radio-button>
                  <el-radio-button label="songs">歌曲数</el-radio-button>
                </el-radio-group>
              </div>
              <div ref="singerPieChart" class="echart pie-chart"></div>
              <!-- 涨粉率折线图 -->
              <div ref="singerFansGrowthChart" class="echart"></div>
            </el-tab-pane>
            <el-tab-pane label="歌曲情感统计" name="song_sentiment">
              <!-- 情感比例柱状图 -->
              <div class="chart-header">
                <span class="chart-title">所有歌曲情感比例对比</span>
                <el-radio-group v-model="sentimentChartType" size="small" @change="loadSentimentChartData">
                  <el-radio-button label="normal">按评论数</el-radio-button>
                  <el-radio-button label="weighted">按点赞加权</el-radio-button>
                </el-radio-group>
              </div>
              <div ref="sentimentBarChart" class="echart bar-chart"></div>
              <!-- 数据表格 -->
              <el-divider>详细数据</el-divider>
              <el-table :data="songSentimentTableData" stripe v-loading="tableLoading" size="default">
                <el-table-column type="index" label="序号" width="60" align="center" />
                <el-table-column prop="song_name" label="歌曲名称" min-width="150" show-overflow-tooltip />
                <el-table-column prop="comment_count" label="评论数" width="90" align="center" />
                <el-table-column prop="avg_like_count" label="平均点赞" width="90" align="center" />
                <el-table-column prop="max_like_count" label="最高点赞" width="90" align="center" />
                <el-table-column label="正面" width="80" align="center">
                  <template #default="scope">
                    <span style="color: #67c23a">{{ scope.row.positive_count }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="负面" width="80" align="center">
                  <template #default="scope">
                    <span style="color: #f56c6c">{{ scope.row.negative_count }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="中性" width="80" align="center">
                  <template #default="scope">
                    <span style="color: #909399">{{ scope.row.neutral_count }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="正面比例" width="100" align="center">
                  <template #default="scope">
                    <el-progress :percentage="scope.row.positive_ratio" :stroke-width="6" :show-text="false" status="success" />
                    <span style="font-size: 12px">{{ scope.row.positive_ratio }}%</span>
                  </template>
                </el-table-column>
                <el-table-column label="负面比例" width="100" align="center">
                  <template #default="scope">
                    <el-progress :percentage="scope.row.negative_ratio" :stroke-width="6" :show-text="false" status="exception" />
                    <span style="font-size: 12px">{{ scope.row.negative_ratio }}%</span>
                  </template>
                </el-table-column>
                <el-table-column label="中性比例" width="100" align="center">
                  <template #default="scope">
                    <el-progress :percentage="scope.row.neutral_ratio" :stroke-width="6" :show-text="false" color="#909399" />
                    <span style="font-size: 12px">{{ scope.row.neutral_ratio }}%</span>
                  </template>
                </el-table-column>
              </el-table>
            </el-tab-pane>
          </el-tabs>
        </template>
      </el-tab-pane>

    </el-tabs>

    <!-- 采集对话框 -->
    <el-dialog v-model="showCollectDialog" title="采集榜单" width="400px">
      <el-form :model="collectForm" label-width="80px">
        <el-form-item label="榜单">
          <el-select v-model="collectForm.ranking_type" style="width: 100%">
            <el-option v-for="(name, key) in RANKING_NAMES" :key="key" :label="name" :value="key" />
          </el-select>
        </el-form-item>
        <el-form-item label="数量">
          <el-input-number v-model="collectForm.page_size" :min="1" :max="500" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCollectDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmCollect">采集</el-button>
      </template>
    </el-dialog>

    <!-- 评论采集对话框 -->
    <el-dialog v-model="showCommentDialog" title="采集评论" width="400px">
      <el-form :model="commentCollectForm" label-width="80px">
        <el-form-item label="歌曲 ID">
          <el-input v-model="commentCollectForm.song_id" placeholder="输入歌曲 ID" />
        </el-form-item>
        <el-form-item label="采集页数">
          <el-input-number v-model="commentCollectForm.pages" :min="1" :max="50" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCommentDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmCollectComments">采集</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import request from '../utils/request'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { TrendCharts, Reading, Refresh } from '@element-plus/icons-vue'
// 导入 echarts-wordcloud 插件
import 'echarts-wordcloud'

const router = useRouter()
const userStore = useUserStore()
const username = ref(userStore.username || '用户')

// Tab 切换
const activeTab = ref('ranking')
const rankingType = ref('hot')

// 加载状态
const rankingLoading = ref(false)
const commentLoading = ref(false)
const singerListLoading = ref(false)
const analysisLoading = ref(false)

// 数据状态标记
const hasData = ref(false)

// 对话框
const showCollectDialog = ref(false)
const showCommentDialog = ref(false)

// 榜单数据
const rankingData = reactive({
  hot: { list: [], page: 1, total: 0 },
  new: { list: [], page: 1, total: 0 },
  rising: { list: [], page: 1, total: 0 },
  popular: { list: [], page: 1, total: 0 }
})

const RANKING_NAMES = {
  hot: '热歌榜',
  new: '新歌榜',
  rising: '网络歌曲榜',
  popular: '影视金曲榜'
}

// 表单
const collectForm = reactive({ ranking_type: 'hot', page_size: 50 })
const commentCollectForm = reactive({ song_id: '', pages: 5 })
const commentForm = reactive({ song_id: '', page: 1, page_size: 15 })
const commentTotal = ref(0)
const rankingForm = reactive({ singer_name: '', song_name: '' })

// 评论列表
const songComments = ref([])
const currentSongName = ref('')

// 情感分析数据
const currentSentimentData = ref(null)

// 歌手一览数据
const singerList = ref([])
const singerListTotal = ref(0)
const singerListForm = reactive({
  page: 1,
  page_size: 20
})

// 搜索歌手
const searchSongId = ref('')
const searchSingerName = ref('')
const showSingerDetailDialog = ref(false)
const currentSingerDetail = ref(null)

// 图表
const playCountChart = ref(null)
const sentimentChart = ref(null)
const wordCloudChart = ref(null)
let playCountChartInstance = null
let sentimentChartInstance = null
let wordCloudChartInstance = null

// 数据分析子 Tab
const analysisSubTab = ref('sentiment_stats')

// 表格加载状态
const tableLoading = ref(false)

// 歌曲情感统计表中数据
const songSentimentTableData = ref([])
const songSentimentTotal = ref(0)

// 情感柱状图
const sentimentBarChart = ref(null)
let sentimentBarChartInstance = null

// 情感柱状图类型：normal-按评论数，weighted-按点赞加权
const sentimentChartType = ref('normal')

// 情感雷达图类型：normal-按评论数，weighted-按点赞加权
const sentimentRadarType = ref('normal')

// 歌手统计图表
const singerFansGrowthChart = ref(null)
const singerPieChart = ref(null)
let singerFansGrowthChartInstance = null
let singerPieChartInstance = null

// 歌手饼状图类型：fans-粉丝数，songs-歌曲数
const singerPieChartType = ref('fans')

// 缓存歌手饼状图数据
const cachedFansPieData = ref(null)
const cachedSongPieData = ref(null)

// 缓存其他图表数据
const cachedHotData = ref(null)
const cachedSentimentChartData = ref(null)
const cachedGrowthData = ref(null)

// 格式化数字
const formatCount = (num) => {
  if (!num && num !== 0) return '0'
  num = Number(num)
  if (num >= 100000000) return (num / 100000000).toFixed(1) + '亿+'
  if (num >= 10000) return (num / 10000).toFixed(1) + 'w+'
  return num.toString()
}

// 格式化热度分数
const formatHotScore = (score) => {
  if (!score && score !== 0) return '0'
  return Number(score).toFixed(1)
}

// 格式化时间戳
const formatTime = (timestamp) => {
  if (!timestamp) return '-'
  // 如果是数字时间戳
  const ts = Number(timestamp)
  if (ts && ts > 1000000000) {
    const date = new Date(ts * 1000)
    return date.toLocaleString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
  }
  return timestamp
}

// ==================== 榜单功能 ====================

const loadRanking = async (type, page = 1) => {
  try {
    const res = await request.get(`/api/qqmusic/ranking/${type}/`, { params: { page, page_size: 10 } })
    const data = res.data.data
    rankingData[type].list = data.list || []
    rankingData[type].page = data.page
    rankingData[type].total = data.total
    // 如果有数据，更新状态
    if (data.list && data.list.length > 0) {
      hasData.value = true
    }
  } catch (error) {
    ElMessage.error(`加载${RANKING_NAMES[type]}失败`)
  }
}

const loadAllRankings = async () => {
  rankingLoading.value = true
  try {
    await Promise.all([
      loadRanking('hot', 1),
      loadRanking('new', 1),
      loadRanking('rising', 1),
      loadRanking('popular', 1)
    ])
    // 移除自动同步歌手，避免拖慢采集速度
    // 用户需要时可手动点击「歌手一览」标签页触发同步
  } catch (error) {
    ElMessage.error('加载榜单数据失败')
  } finally {
    rankingLoading.value = false
  }
}

const confirmCollect = async () => {
  ElMessage.info('正在调用hive接口采集数据...');
  try {
    await request.post('/api/qqmusic/collect_ranking_by_type/', {
      ranking_type: collectForm.ranking_type,
      page_size: collectForm.page_size
    })
    ElMessage.success(`${RANKING_NAMES[collectForm.ranking_type]}采集完成`)
    showCollectDialog.value = false
    // 采集后自动刷新该榜单，等待加载完成后再设置 hasData
    await loadRanking(collectForm.ranking_type, 1)
    // 检查是否有数据再设置 hasData
    if (rankingData[collectForm.ranking_type].list.length > 0) {
      hasData.value = true
    }
  } catch (error) {
    ElMessage.error('采集失败')
  }
}

// 筛选榜单数据
const filterRanking = async () => {
  if (!rankingForm.singer_name && !rankingForm.song_name) {
    ElMessage.warning('请输入歌手姓名或歌曲名称')
    return
  }
  rankingLoading.value = true
  try {
    const params = { limit: 100 }
    if (rankingForm.singer_name) {
      params.singer_name = rankingForm.singer_name
    }
    if (rankingForm.song_name) {
      params.song_name = rankingForm.song_name
    }
    const res = await request.get('/api/qqmusic/singer_songs/', { params })
    // 将查询结果分配到所有榜单类型中显示
    const songs = res.data.data?.songs || []
    ;['hot', 'new', 'rising', 'popular'].forEach(type => {
      rankingData[type].list = songs.filter(s => {
        // 根据榜单类型过滤
        const rankingMap = {
          'hot': 'HotSongRanking',
          'new': 'NewSongRanking',
          'rising': 'RisingSongRanking',
          'popular': 'PopularIndexRanking'
        }
        return s.ranking_type === rankingMap[type]
      })
    })
    ElMessage.success(`找到 ${songs.length} 首歌曲`)
  } catch (error) {
    ElMessage.error('查询失败')
  } finally {
    rankingLoading.value = false
  }
}

const resetRankingFilter = () => {
  rankingForm.singer_name = ''
  rankingForm.song_name = ''
  // 重置后重新加载所有榜单
  loadAllRankings()
}

// 刷新榜单
const refreshRanking = (type) => {
  loadRanking(type, 1)
  ElMessage.success(`已刷新${RANKING_NAMES[type]}`)
}

const getFilteredRankingData = (type) => {
  return rankingData[type].list || []
}

// ==================== 热点分析图表 ====================

// 统一加载数据分析模块所有图表数据
const loadAnalysisData = async () => {
  analysisLoading.value = true
  tableLoading.value = true
  try {
    // 并行请求所有数据分析接口
    const [hotRes, sentimentTableRes, sentimentChartRes, growthRes, fansPieRes, songPieRes] = await Promise.all([
      request.get('/api/qqmusic/daily_hot_analysis/', { params: { limit: 5 } }),
      request.get('/api/qqmusic/get_data_analysis_tables/', { params: { table_type: 'song_sentiment' } }),
      request.get('/api/qqmusic/get_song_sentiment_chart/', { params: { weighted: false, limit: 20 } }),
      request.get('/api/qqmusic/get_singer_fans_growth/'),
      request.get('/api/qqmusic/get_singer_fans_pie/'),
      request.get('/api/qqmusic/get_singer_song_pie/')
    ])

    // 热点趋势图数据
    const hotData = hotRes.data.data
    cachedHotData.value = hotData

    // 歌曲情感统计表数据
    const sentimentTableData = sentimentTableRes.data.data
    songSentimentTableData.value = sentimentTableData.list || []
    songSentimentTotal.value = sentimentTableData.total || 0

    // 歌曲情感柱状图数据
    const sentimentChartData = sentimentChartRes.data.data.chart
    cachedSentimentChartData.value = sentimentChartData

    // 歌手数据
    const growthData = growthRes.data.data.chart
    cachedGrowthData.value = growthData
    const fansPieData = fansPieRes.data.data.chart
    const songPieData = songPieRes.data.data.chart

    // 缓存歌手饼状图数据
    cachedFansPieData.value = fansPieData
    cachedSongPieData.value = songPieData

    await nextTick()

    // 根据当前激活的 Tab 渲染对应的图表
    if (analysisSubTab.value === 'chart') {
      // 1. 加载热点趋势图
      if (playCountChart.value) {
        if (playCountChartInstance) {
          playCountChartInstance.dispose()
        }
        playCountChartInstance = echarts.init(playCountChart.value)
        playCountChartInstance.setOption({
          tooltip: { trigger: 'axis' },
          xAxis: { type: 'category', data: hotData.chart.song_names || [], axisLabel: { rotate: 30 } },
          yAxis: [{ type: 'value', name: '播放量' }, { type: 'value', name: '增长率 (%)' }],
          series: [
            { name: '播放量', type: 'bar', data: hotData.chart.play_counts || [] },
            { name: '增长率', type: 'line', yAxisIndex: 1, data: hotData.chart.growth_rates || [] }
          ]
        })
      }
    } else if (analysisSubTab.value === 'song_sentiment') {
      // 2. 加载歌曲情感柱状图
      if (sentimentBarChart.value) {
        if (sentimentBarChartInstance) {
          sentimentBarChartInstance.dispose()
        }
        sentimentBarChartInstance = echarts.init(sentimentBarChart.value)

        const title = '所有歌曲情感比例对比（按评论数）'
        sentimentBarChartInstance.setOption({
          title: { text: title, left: 'center', top: 10 },
          tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
          legend: { data: ['正面', '负面', '中性'], top: '10%' },
          grid: { left: '3%', right: '4%', bottom: '3%', top: '20%', containLabel: true },
          xAxis: {
            type: 'category',
            data: sentimentChartData.song_names || [],
            axisLabel: { rotate: 30, interval: 0 }
          },
          yAxis: { type: 'value', name: '比例 (%)' },
          series: [
            { name: '正面', type: 'bar', stack: 'total', data: sentimentChartData.positive_ratios || [], itemStyle: { color: '#67c23a' } },
            { name: '负面', type: 'bar', stack: 'total', data: sentimentChartData.negative_ratios || [], itemStyle: { color: '#f56c6c' } },
            { name: '中性', type: 'bar', stack: 'total', data: sentimentChartData.neutral_ratios || [], itemStyle: { color: '#909399' } }
          ]
        })
      }
    } else if (analysisSubTab.value === 'singer_stats') {
      // 3. 加载涨粉率折线图
      if (singerFansGrowthChart.value) {
        if (singerFansGrowthChartInstance) {
          singerFansGrowthChartInstance.dispose()
        }
        singerFansGrowthChartInstance = echarts.init(singerFansGrowthChart.value)

        singerFansGrowthChartInstance.setOption({
          title: { text: '歌手涨粉率 Top 10', left: 'center', top: 10 },
          tooltip: {
            trigger: 'axis',
            formatter: function (params) {
              const param = params[0]
              const idx = param.dataIndex
              const fansCount = growthData.fans_counts ? growthData.fans_counts[idx] : 0
              const songCount = growthData.song_counts ? growthData.song_counts[idx] : 0
              return `${param.name}<br/>涨粉率：${param.value.toFixed(2)}<br/>粉丝数：${fansCount}<br/>歌曲数：${songCount}`
            }
          },
          grid: { left: '3%', right: '4%', bottom: '15%', top: '15%', containLabel: true },
          xAxis: { type: 'category', data: growthData.singer_names || [], axisLabel: { rotate: 30, interval: 0 } },
          yAxis: { type: 'value', name: '涨粉率 (粉丝数/歌曲数)' },
          series: [{
            type: 'line',
            data: growthData.fans_ratios || [],
            smooth: true,
            lineStyle: { color: '#409eff', width: 3 },
            itemStyle: { color: '#409eff' },
            areaStyle: { color: 'rgba(64, 158, 255, 0.2)' },
            label: { show: true, position: 'top', formatter: '{c}' }
          }]
        })
      }

      // 4. 加载歌手饼状图
      loadSingerPieChart()
    }

    ElMessage.success('数据分析加载成功')
  } catch (error) {
    ElMessage.error('加载数据分析失败')
  } finally {
    analysisLoading.value = false
    tableLoading.value = false
  }
}

// ==================== 数据分析表格 ====================

// 加载情感柱状图数据
const loadSentimentChartData = async () => {
  try {
    const res = await request.get('/api/qqmusic/get_song_sentiment_chart/', {
      params: {
        weighted: sentimentChartType.value === 'weighted',
        limit: 20
      }
    })
    const data = res.data.data
    const chart = data.chart

    await nextTick()
    // 先销毁旧实例，避免重复叠加
    if (sentimentBarChartInstance) {
      sentimentBarChartInstance.dispose()
      sentimentBarChartInstance = null
    }
    sentimentBarChartInstance = echarts.init(sentimentBarChart.value)

    const title = sentimentChartType.value === 'weighted'
      ? '所有歌曲情感比例对比（按点赞加权）'
      : '所有歌曲情感比例对比（按评论数）'

    sentimentBarChartInstance.setOption({
      title: {
        text: title,
        left: 'center',
        top: 10
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: function (params) {
          let result = params[0].name + '<br/>'
          params.forEach(param => {
            const color = param.marker
            result += color + param.seriesName + ': ' + param.value + '%<br/>'
          })
          return result
        }
      },
      legend: {
        data: ['正面', '负面', '中性'],
        top: 50
      },
      grid: {
        left: '3%',
        right: '4%',
        bottom: '15%',
        top: '15%',
        containLabel: true
      },
      xAxis: {
        type: 'category',
        data: chart.song_names || [],
        axisLabel: {
          rotate: 30,
          interval: 0
        }
      },
      yAxis: {
        type: 'value',
        name: '比例 (%)',
        max: 100
      },
      series: [
        {
          name: '正面',
          type: 'bar',
          stack: 'total',
          barMaxWidth: 50,
          itemStyle: { color: '#67c23a' },
          data: chart.positive_ratios || []
        },
        {
          name: '负面',
          type: 'bar',
          stack: 'total',
          barMaxWidth: 50,
          itemStyle: { color: '#f56c6c' },
          data: chart.negative_ratios || []
        },
        {
          name: '中性',
          type: 'bar',
          stack: 'total',
          barMaxWidth: 50,
          itemStyle: { color: '#909399' },
          data: chart.neutral_ratios || []
        }
      ]
    })
  } catch (error) {
    ElMessage.error('加载情感柱状图失败')
  }
}

// ==================== 情感分析图表 ====================

const loadSentimentData = async () => {
  if (!commentForm.song_id) {
    ElMessage.warning('请先在评论管理中选择歌曲')
    return
  }
  // 过滤 ID，只保留数字
  const filteredId = commentForm.song_id.replace(/\D+/g, '')
  if (!filteredId) {
    ElMessage.warning('歌曲 ID 必须包含数字')
    return
  }
  try {
    const res = await request.get('/api/qqmusic/sentiment_analysis/', {
      params: { song_id: filteredId, weighted: sentimentRadarType.value === 'weighted' }
    })
    const data = res.data.data
    if (!data || !data.radar) {
      ElMessage.warning('该歌曲暂无情感分析数据，请先点击「情感分析」按钮')
      return
    }

    // 保存当前歌曲情感数据
    currentSentimentData.value = data.radar

    await nextTick()
    // 先销毁旧实例，避免重复叠加
    if (sentimentChartInstance) {
      sentimentChartInstance.dispose()
      sentimentChartInstance = null
    }
    sentimentChartInstance = echarts.init(sentimentChart.value)

    // 雷达图数据
    const positiveRatio = data.radar.positive_ratio
    const negativeRatio = data.radar.negative_ratio
    const neutralRatio = data.radar.neutral_ratio

    const titleText = sentimentRadarType.value === 'weighted'
      ? `《${currentSongName.value || data.radar.song_name || '未知歌曲'}》评论情感分布（按点赞加权）`
      : `《${currentSongName.value || data.radar.song_name || '未知歌曲'}》评论情感分布（按评论数）`

    sentimentChartInstance.setOption({
      title: {
        text: titleText,
        left: 'center',
        top: 10
      },
      tooltip: {
        trigger: 'item'
      },
      radar: {
        indicator: [
          { name: '正面', max: 100 },
          { name: '负面', max: 100 },
          { name: '中性', max: 100 }
        ],
        radius: '65%',
        axisName: {
          color: '#303133',
          fontSize: 14,
          fontWeight: 'bold'
        }
      },
      series: [{
        type: 'radar',
        data: [{
          value: [positiveRatio, negativeRatio, neutralRatio],
          name: '情感分布'
        }],
        areaStyle: {
          color: 'rgba(102, 194, 60, 0.3)'
        },
        lineStyle: {
          color: '#67c23a',
          width: 2
        },
        itemStyle: {
          color: '#67c23a'
        }
      }]
    })

    // 加载词云图（使用当前歌曲 ID）
    await loadWordCloudData(commentForm.song_id)

    ElMessage.success('情感数据加载成功')
  } catch (error) {
    if (error.response?.status === 404) {
      ElMessage.warning('该歌曲暂无情感分析数据，请先分析评论情感')
    } else {
      ElMessage.error('加载失败')
    }
  }
}

// 加载指定歌曲的词云图
const loadWordCloudData = async (songId) => {
  // 过滤 ID，只保留数字
  const rawId = songId || commentForm.song_id || ''
  const filteredId = rawId.replace(/\D+/g, '')
  if (!filteredId) {
    return
  }
  try {
    const res = await request.get('/api/qqmusic/get_comment_wordcloud/', {
      params: {
        song_id: filteredId,
        limit: 100
      }
    })
    const data = res.data.data
    if (!data.words || data.words.length === 0) {
      // 没有词云数据时不显示错误，继续显示空图表
      return
    }
    await nextTick()
    // 先销毁旧实例，避免重复叠加
    if (wordCloudChartInstance) {
      wordCloudChartInstance.dispose()
      wordCloudChartInstance = null
    }
    wordCloudChartInstance = echarts.init(wordCloudChart.value)

    // 生成颜色列表
    const colors = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de', '#3ba272', '#fc8452', '#9a60b4', '#ea7ccc']

    wordCloudChartInstance.setOption({
      tooltip: {
        show: true,
        formatter: function (param) {
          return param.name + ': ' + param.value
        }
      },
      series: [{
        type: 'wordCloud',
        shape: 'circle',
        left: 'center',
        top: 'center',
        width: '90%',
        height: '90%',
        right: null,
        bottom: null,
        sizeRange: [12, 60],
        rotationRange: [-90, 90],
        rotationStep: 45,
        gridSize: 8,
        drawOutOfBound: false,
        layoutAnimation: true,
        textStyle: {
          fontFamily: 'sans-serif',
          fontWeight: 'bold',
          color: function () {
            return colors[Math.floor(Math.random() * colors.length)]
          }
        },
        emphasis: {
          focus: 'self',
          textStyle: {
            shadowBlur: 10,
            shadowColor: 'rgba(0, 0, 0, 0.3)'
          }
        },
        data: data.words.map(item => ({
          name: item.name,
          value: item.value
        }))
      }]
    })
  } catch (error) {
    console.error('加载词云失败:', error)
  }
}

// ==================== 歌手一览 ====================

const loadLocalSingerList = async () => {
  singerListLoading.value = true
  try {
    const res = await request.get('/api/qqmusic/singer_list_local/', {
      params: {
        page: singerListForm.page,
        page_size: singerListForm.page_size
      }
    })
    const data = res.data.data
    singerList.value = data.list || []
    singerListTotal.value = data.total || 0
    if (data.list && data.list.length > 0) {
      hasData.value = true
    }
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    singerListLoading.value = false
  }
}

const syncSingers = async () => {
  try {
    await request.post('/api/qqmusic/sync_singer_to_db/')
    // 静默同步，不显示提示
    loadLocalSingerList()
  } catch (error) {
  }
}

// 根据歌曲 ID 搜索歌手
const searchSingerBySongId = async () => {
  if (!searchSongId.value) {
    ElMessage.warning('请输入歌曲 ID')
    return
  }
  // 过滤 ID，只保留数字
  const filteredId = searchSongId.value.replace(/\D+/g, '')
  if (!filteredId) {
    ElMessage.warning('歌曲 ID 必须包含数字')
    return
  }
  singerListLoading.value = true
  try {
    // 第一步：根据歌曲 ID 查找歌手 MID
    const res = await request.get('/api/qqmusic/get_singer_mid_by_song_id/', {
      params: { song_id: filteredId }
    })
    if (res.data.code === 0 && res.data.data) {
      const singerMid = res.data.data.singer_mid
      // 第二步：根据歌手 MID 获取详情（如果数据库没有会自动从 API 获取）
      const singerRes = await request.get('/api/qqmusic/get_singer_by_mid/', {
        params: { singer_mid: singerMid }
      })
      if (singerRes.data.code === 0 && singerRes.data.data) {
        currentSingerDetail.value = singerRes.data.data
        showSingerDetailDialog.value = true
        // 搜索成功后刷新歌手列表，重置到第一页
        singerListForm.page = 1
        await loadLocalSingerList()
        // 清空搜索框，显示分页组件
        searchSongId.value = ''
        ElMessage.success('已找到歌手并添加到列表')
      } else {
        ElMessage.error('未找到该歌手信息')
      }
    } else {
      ElMessage.error('未找到该歌曲对应的歌手信息')
    }
  } catch (error) {
    if (error.response?.status === 404) {
      ElMessage.error('歌手不存在，请先爬取榜单数据')
    } else if (error.response?.data?.message) {
      ElMessage.error(error.response.data.message)
    } else {
      ElMessage.error('查询失败：' + (error.response?.data?.message || '未知错误'))
    }
  } finally {
    singerListLoading.value = false
  }
}

// 按歌手姓名过滤（前端过滤）
const filterSingerByName = () => {
  if (!searchSingerName.value) {
    ElMessage.warning('请输入歌手姓名')
    return
  }
  // 前端过滤，重置到第一页
  singerListForm.page = 1
}

// 重置歌手搜索
const resetSingerSearch = () => {
  searchSingerName.value = ''
  singerListForm.page = 1
}

// 刷新歌手列表
const refreshSingerList = async () => {
  await loadLocalSingerList()
  ElMessage.success('已刷新歌手列表')
}


// ==================== 评论管理 ====================

const loadSongComments = async () => {
  if (!commentForm.song_id) {
    ElMessage.warning('请输入歌曲 ID')
    return
  }
  // 过滤 ID，只保留数字
  const filteredId = commentForm.song_id.replace(/\D+/g, '')
  if (!filteredId) {
    ElMessage.warning('歌曲 ID 必须包含数字')
    return
  }
  commentLoading.value = true
  try {
    const res = await request.get('/api/qqmusic/get_song_comments/', {
      params: {
        song_id: filteredId,
        page: commentForm.page,
        page_size: commentForm.page_size
      }
    })
    songComments.value = res.data.data?.comments || []
    commentTotal.value = res.data.data?.total || 0
    // 获取歌曲名称
    currentSongName.value = res.data.data?.song_name || ''
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    commentLoading.value = false
  }
}

const confirmCollectComments = async () => {
  ElMessage.info('正在调用hive接口采集评论数据...');
  if (!commentCollectForm.song_id) {
    ElMessage.warning('请输入歌曲 ID')
    return
  }
  // 过滤 ID，只保留数字
  const filteredId = commentCollectForm.song_id.replace(/\D+/g, '')
  if (!filteredId) {
    ElMessage.warning('歌曲 ID 必须包含数字')
    return
  }
  try {
    const res = await request.post('/api/qqmusic/collect_song_comments/', {
      song_id: filteredId,
      pages: commentCollectForm.pages
    })
    ElMessage.success(`评论采集完成，共 ${res.data.count} 条`)
    showCommentDialog.value = false
    // 自动加载刚采集的评论
    commentForm.song_id = filteredId
    commentForm.page = 1
    await loadSongComments()
    // 自动切换到评论管理 Tab
    activeTab.value = 'comments'
  } catch (error) {
    ElMessage.error('采集失败')
  }
}

// ==================== 情感分析 ====================

const handleAnalyzeSentiment = async () => {
  try {
    // 分析所有已采集评论的歌曲情感（默认最多 50 首）
    const res = await request.post('/api/qqmusic/analyze_all_sentiment/', { limit: 100, max_songs: 50 })
    ElMessage.success(res.data.message || '情感分析完成')
    // 自动切换到评论情感 Tab 并加载数据
    activeTab.value = 'sentiment'
    loadSentimentData()
  } catch (error) {
    if (error.response?.status === 404) {
      ElMessage.warning('暂无评论数据，请先在「评论管理」中采集评论')
    } else {
      ElMessage.error(error.response?.data?.error || '分析失败')
    }
  }
}

// ==================== 评论情感分析（单首歌曲） ====================

const analyzeSongSentiment = async () => {
  if (!commentForm.song_id) {
    ElMessage.warning('请先输入歌曲 ID')
    return
  }
  // 过滤 ID，只保留数字
  const filteredId = commentForm.song_id.replace(/\D+/g, '')
  if (!filteredId) {
    ElMessage.warning('歌曲 ID 必须包含数字')
    return
  }
  if (!currentSongName.value) {
    // 如果没有歌曲名称，先加载评论获取歌曲名称
    await loadSongComments()
  }
  try {
    // 调用后端 API 分析当前歌曲的评论情感（传入 song_id 只分析这一首）
    const res = await request.post('/api/qqmusic/analyze_all_sentiment/', {
      limit: 100,
      song_id: filteredId
    })
    ElMessage.success(res.data.message || '情感分析完成')
    // 自动切换到情感分析 Tab 并加载数据
    activeTab.value = 'sentiment'
    await nextTick()
    await loadSentimentData()
  } catch (error) {
    if (error.response?.status === 404) {
      ElMessage.warning('暂无评论数据，请先在「评论管理」中采集评论')
    } else {
      ElMessage.error(error.response?.data?.error || '分析失败')
    }
  }
}

// 刷新评论
const refreshComments = async () => {
  if (!commentForm.song_id) {
    ElMessage.warning('请输入歌曲 ID')
    return
  }
  await loadSongComments()
  ElMessage.success('已刷新评论')
}

// 刷新情感分析
const refreshSentiment = async () => {
  await loadSentimentData()
  ElMessage.success('已刷新情感分析数据')
}

// 退出登录
const handleLogout = () => {
  userStore.logout()
  router.push('/login')
}

// 窗口大小变化时重绘图表
window.addEventListener('resize', () => {
  if (playCountChartInstance && !playCountChartInstance.isDisposed) playCountChartInstance.resize()
  if (sentimentChartInstance && !sentimentChartInstance.isDisposed) sentimentChartInstance.resize()
  if (wordCloudChartInstance && !wordCloudChartInstance.isDisposed) wordCloudChartInstance.resize()
  if (sentimentBarChartInstance && !sentimentBarChartInstance.isDisposed) sentimentBarChartInstance.resize()
  if (singerFansGrowthChartInstance && !singerFansGrowthChartInstance.isDisposed) singerFansGrowthChartInstance.resize()
  if (singerPieChartInstance && !singerPieChartInstance.isDisposed) singerPieChartInstance.resize()
})

// 计算属性：过滤歌手名为空的数据，支持按歌手姓名搜索
const filteredSingerList = computed(() => {
  let list = singerList.value.filter(singer => singer.singer_name && singer.singer_name.trim() !== '')
  // 如果输入了歌手姓名，进行过滤
  if (searchSingerName.value) {
    list = list.filter(singer => singer.singer_name.includes(searchSingerName.value))
  }
  return list
})

// 序号计算方法
const getSingerIndex = (index) => {
  return (singerListForm.page - 1) * singerListForm.page_size + index + 1
}

const getRankingIndex = (index) => {
  const type = rankingType.value
  return (rankingData[type].page - 1) * 10 + index + 1
}

const getCommentIndex = (index) => {
  return (commentForm.page - 1) * commentForm.page_size + index + 1
}

// Tab 切换时自动加载对应数据
const handleTabChange = async (tab) => {
  if (tab === 'singer_list') {
    // 切换到歌手一览 Tab 时，加载本地歌手列表
    await loadLocalSingerList()
  }
  if (tab === 'sentiment' && commentForm.song_id) {
    // 切换到情感分析 Tab 时，如果有当前歌曲 ID，自动加载数据
    await loadSentimentData()
  }
}

// 数据分析子 Tab 切换
const handleAnalysisSubTabChange = async (subTab) => {
  // 使用缓存的数据渲染图表
  await nextTick()

  if (subTab === 'chart' && cachedHotData.value) {
    // 渲染热点趋势图
    if (playCountChart.value) {
      if (playCountChartInstance) {
        playCountChartInstance.dispose()
      }
      playCountChartInstance = echarts.init(playCountChart.value)
      const hotData = cachedHotData.value
      playCountChartInstance.setOption({
        tooltip: { trigger: 'axis' },
        xAxis: { type: 'category', data: hotData.chart.song_names || [], axisLabel: { rotate: 30 } },
        yAxis: [{ type: 'value', name: '播放量' }, { type: 'value', name: '增长率 (%)' }],
        series: [
          { name: '播放量', type: 'bar', data: hotData.chart.play_counts || [] },
          { name: '增长率', type: 'line', yAxisIndex: 1, data: hotData.chart.growth_rates || [] }
        ]
      })
    }
  } else if (subTab === 'song_sentiment' && cachedSentimentChartData.value) {
    // 渲染歌曲情感柱状图
    loadSentimentChartData()
  } else if (subTab === 'singer_stats' && cachedFansPieData.value && cachedSongPieData.value && cachedGrowthData.value) {
    // 渲染歌手统计图表 - 使用缓存的涨粉率数据
    const growthData = cachedGrowthData.value

    // 渲染涨粉率折线图
    if (singerFansGrowthChart.value) {
      if (singerFansGrowthChartInstance) {
        singerFansGrowthChartInstance.dispose()
      }
      singerFansGrowthChartInstance = echarts.init(singerFansGrowthChart.value)
      singerFansGrowthChartInstance.setOption({
        title: { text: '歌手涨粉率 Top 10', left: 'center', top: 10 },
        tooltip: {
          trigger: 'axis',
          formatter: function (params) {
            const param = params[0]
            const idx = param.dataIndex
            const fansCount = growthData.fans_counts ? growthData.fans_counts[idx] : 0
            const songCount = growthData.song_counts ? growthData.song_counts[idx] : 0
            return `${param.name}<br/>涨粉率：${param.value.toFixed(2)}<br/>粉丝数：${fansCount}<br/>歌曲数：${songCount}`
          }
        },
        grid: { left: '3%', right: '4%', bottom: '15%', top: '15%', containLabel: true },
        xAxis: { type: 'category', data: growthData.singer_names || [], axisLabel: { rotate: 30, interval: 0 } },
        yAxis: { type: 'value', name: '涨粉率 (粉丝数/歌曲数)' },
        series: [{
          type: 'line',
          data: growthData.fans_ratios || [],
          smooth: true,
          lineStyle: { color: '#409eff', width: 3 },
          itemStyle: { color: '#409eff' },
          areaStyle: { color: 'rgba(64, 158, 255, 0.2)' },
          label: { show: true, position: 'top', formatter: '{c}' }
        }]
      })
    }
    // 渲染歌手饼状图
    loadSingerPieChart()
  }
}

// ==================== 歌手统计图表 ====================

// 加载歌手统计图表数据
const loadSingerCharts = async () => {
  try {
    // 并行请求三个接口
    const [growthRes, fansPieRes, songPieRes] = await Promise.all([
      request.get('/api/qqmusic/get_singer_fans_growth/'),
      request.get('/api/qqmusic/get_singer_fans_pie/'),
      request.get('/api/qqmusic/get_singer_song_pie/')
    ])

    const growthData = growthRes.data.data.chart
    const fansPieData = fansPieRes.data.data.chart
    const songPieData = songPieRes.data.data.chart

    // 缓存数据
    cachedFansPieData.value = fansPieData
    cachedSongPieData.value = songPieData

    await nextTick()

    // 1. 涨粉率折线图
    if (singerFansGrowthChart.value) {
      if (singerFansGrowthChartInstance) {
        singerFansGrowthChartInstance.dispose()
      }
      singerFansGrowthChartInstance = echarts.init(singerFansGrowthChart.value)

      singerFansGrowthChartInstance.setOption({
        title: {
          text: '歌手涨粉率 Top 10',
          left: 'center',
          top: 10
        },
        tooltip: {
          trigger: 'axis',
          formatter: function (params) {
            const param = params[0]
            const idx = param.dataIndex
            const fansCount = growthData.fans_counts ? growthData.fans_counts[idx] : 0
            const songCount = growthData.song_counts ? growthData.song_counts[idx] : 0
            return `${param.name}<br/>涨粉率：${param.value.toFixed(2)}<br/>粉丝数：${fansCount}<br/>歌曲数：${songCount}`
          }
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          top: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: growthData.singer_names || [],
          axisLabel: {
            rotate: 30,
            interval: 0
          }
        },
        yAxis: {
          type: 'value',
          name: '涨粉率 (粉丝数/歌曲数)'
        },
        series: [{
          type: 'line',
          data: growthData.fans_ratios || [],
          smooth: true,
          lineStyle: {
            color: '#409eff',
            width: 3
          },
          itemStyle: {
            color: '#409eff'
          },
          areaStyle: {
            color: 'rgba(64, 158, 255, 0.2)'
          },
          label: {
            show: true,
            position: 'top',
            formatter: '{c}'
          }
        }]
      })
    }

    // 2. 加载饼状图
    loadSingerPieChart()

    ElMessage.success('歌手数据加载成功')
  } catch (error) {
    ElMessage.error('加载歌手数据失败')
  }
}

// 加载歌手饼状图
const loadSingerPieChart = () => {
  // 使用缓存的数据
  const fansPieData = cachedFansPieData.value
  const songPieData = cachedSongPieData.value

  if (!fansPieData || !songPieData) return

  if (singerPieChart.value) {
    if (singerPieChartInstance) {
      singerPieChartInstance.dispose()
    }
    singerPieChartInstance = echarts.init(singerPieChart.value)

    const colors = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de', '#3ba272', '#fc8452']

    // 根据类型选择数据
    const isFans = singerPieChartType.value === 'fans'
    const chartData = isFans ? fansPieData : songPieData
    const title = isFans ? '粉丝数 Top 7' : '歌曲数 Top 7'
    const dataKey = isFans ? 'fans_counts' : 'song_counts'

    singerPieChartInstance.setOption({
      title: {
        text: title,
        left: 'center',
        top: 10
      },
      tooltip: {
        trigger: 'item',
        formatter: '{b}: {c} ({d}%)'
      },
      legend: {
        orient: 'vertical',
        left: 'left',
        top: 'middle'
      },
      series: [{
        type: 'pie',
        radius: '60%',
        data: (chartData.singer_names || []).map((name, index) => ({
          name: name,
          value: chartData[dataKey][index],
          itemStyle: { color: colors[index % colors.length] }
        })),
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        },
        label: {
          formatter: '{b}\n{c}'
        }
      }]
    })
  }
}

onMounted(() => {
  loadAllRankings()
  syncSingers()
})
</script>

<style scoped>
.dashboard-container {
  min-height: 100vh;
  width: 100vw;
  padding: 20px;
  box-sizing: border-box;
  background-image: url('/img/dashboard-bg.jpg');
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  background-attachment: fixed;
  --el-bg-color: rgba(255, 255, 255, 0.8);
  --el-bg-color-overlay: rgba(255, 255, 255, 0.8);
  --el-table-bg-color: rgba(255, 255, 255, 0.8);
  --el-table-tr-bg-color: rgba(255, 255, 255, 0.8);
  --el-table-header-bg-color: rgba(255, 255, 255, 0.8);
  --el-table-row-hover-bg-color: rgba(255, 255, 255, 0.8);
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 15px;
}

.actions {
  margin-bottom: 20px;
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.data-actions {
  margin-bottom: 15px;
}

.echart {
  height: 400px;
}

.bar-chart {
  height: 500px;
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.chart-title {
  font-size: 16px;
  font-weight: bold;
}

.pagination {
  margin-top: 15px;
  text-align: center;
}

.song-name-header {
  margin-bottom: 15px;
}

.sentiment-summary {
  display: flex;
  gap: 15px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.summary-card {
  flex: 1;
  min-width: 150px;
}

.sentiment-card {
  width: 50%;
  margin: 0 auto;
}

.wordcloud-wrapper {
  width: 50%;
  margin: 0 auto;
}

.summary-item {
  display: flex;
  justify-content: center;
}

.inner-tabs {
  margin-top: 10px;
}

.status-alert {
  margin-bottom: 20px;
}

.singer-list-container {
  min-height: 400px;
}

.filter-bar {
  margin-bottom: 15px;
  background: #f5f7fa;
  padding: 10px 15px;
  border-radius: 4px;
}

.singer-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.analysis-sub-tabs {
  margin-top: 10px;
}

.singer-name {
  font-weight: 500;
}

.representative-works {
  color: #606266;
  font-size: 14px;
}

.no-data {
  color: #c0c4cc;
}

.pie-charts-container {
  display: flex;
  gap: 20px;
  margin-top: 20px;
}

.pie-chart-wrapper {
  flex: 1;
  min-width: 0;
}

.pie-chart {
  height: 400px;
}

.singer-detail {
  .singer-header {
    display: flex;
    align-items: center;
    gap: 15px;
    margin-bottom: 20px;
  }
  .singer-header-info {
    h3 {
      margin: 0 0 8px 0;
      font-size: 18px;
    }
    .other-name {
      margin: 0;
      color: #909399;
      font-size: 14px;
    }
  }
  .singer-description {
    max-height: 200px;
    overflow-y: auto;
    white-space: pre-wrap;
    word-break: break-all;
  }
}
</style>
