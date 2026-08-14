// frontend/src/utils/request.js
import axios from 'axios'
import { ElMessage } from 'element-plus'

// 创建 axios
const service = axios.create({
  baseURL: 'http://127.0.0.1:8000', // 你的后端地址
  timeout: 0 // 不设置超时时间（采集接口可能需要较长时间）
})

// 请求拦截器
service.interceptors.request.use(
  (config) => {
    // 毕业设计演示用，不需要 Token
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
service.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    ElMessage.error(error.message || '请求失败')
    return Promise.reject(error)
  }
)

export default service
