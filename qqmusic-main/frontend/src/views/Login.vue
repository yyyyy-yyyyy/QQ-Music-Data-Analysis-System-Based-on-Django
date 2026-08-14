<script setup>
import { ref } from 'vue'
import { useUserStore } from '../stores/user'
import { useRouter } from 'vue-router'
import { User, Lock } from '@element-plus/icons-vue'

const userStore = useUserStore()
const router = useRouter()

const loading = ref(false)
const form = ref({
  username: '',
  password: ''
})

const handleLogin = async () => {
  if (!form.value.username || !form.value.password) return
  loading.value = true
  const success = await userStore.login(form.value)
  loading.value = false

  if (success) {
    router.push('/')
  }
}


const handleAdmin = () => {
  window.location.href = 'http://127.0.0.1:8000/admin/'
}
</script>

<template>
<div class="login-container">
    <el-card class="login-card">
      <template #header>
        <div class="card-header">
          <h2>🎵 QQ 音乐数据平台登录</h2>
        </div>
      </template>

      <el-form :model="form" label-width="0px">
        <el-form-item>
          <el-input v-model="form.username" placeholder="用户名" prefix-icon="User" size="large" />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="form.password"
            placeholder="密码"
            prefix-icon="Lock"
            type="password"
            show-password
            size="large"
            @keyup.enter="handleLogin"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" class="login-btn" @click="handleLogin" size="large">
            立即登录
          </el-button>
        </el-form-item>
        <el-form-item>
          <div class="register-link">
            <el-button type="info" link @click="handleAdmin">
                管理员登录
            </el-button>
          </div>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.login-container {
  height: 100vh;
  width: 100vw;
  display: flex;
  justify-content: center;
  align-items: center;
  background-image: url('/img/login-bg.jpg');
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
  background-attachment: fixed;
}
.login-card {
  width: 400px;
  background-color: rgba(255, 255, 255, 0.7);
}
.login-card :deep(.el-card__body) {
  background-color: transparent;
}
.login-card :deep(.el-card__header) {
  background-color: transparent;
}
.card-header {
  text-align: center;
}
.login-btn {
  width: 100%;
}
/* 添加注册链接样式 */
.register-link {
  text-align: center;
  width: 100%;
}
</style>