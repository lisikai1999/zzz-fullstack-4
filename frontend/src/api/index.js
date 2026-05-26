import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

function extractErrorMessage(err) {
  if (err.code === 'ECONNABORTED' || err.message?.includes('timeout')) {
    return '请求超时，请检查网络连接后重试'
  }

  if (!err.response) {
    return '网络连接失败，请检查网络后重试'
  }

  const status = err.response.status
  const data = err.response.data

  if (data?.detail) {
    const detail = data.detail
    const messageMap = {
      'Invalid credentials': '用户名或密码错误',
      'Invalid token': '登录已过期，请重新登录',
      'User not found': '用户不存在',
      'Username or email already exists': '用户名或邮箱已被注册',
      'Calendar not found': '日历不存在',
      'Event not found': '日程不存在',
      'Team not found': '团队不存在',
      'Meeting not found': '会议不存在',
      'Not a participant': '您不是该会议的参与者',
      'No edit permission': '您没有编辑权限',
      'Already a member': '该用户已是团队成员',
      'Member not found': '成员不存在',
      'Share not found': '共享记录不存在',
      'Slot not found': '时间段不存在',
      'Calendar not found or no permission': '日历不存在或无权限',
      'GitHub OAuth failed': 'GitHub 登录失败，请重试',
    }
    return messageMap[detail] || detail
  }

  const statusMessages = {
    400: '请求参数有误，请检查后重试',
    403: '没有权限执行此操作',
    404: '请求的资源不存在',
    405: '不支持的操作',
    409: '数据冲突，请刷新后重试',
    413: '上传文件过大',
    422: '提交的数据格式不正确，请检查后重试',
    429: '操作过于频繁，请稍后再试',
    500: '服务器内部错误，请稍后重试',
    502: '服务暂时不可用，请稍后重试',
    503: '服务维护中，请稍后重试',
  }

  return statusMessages[status] || `请求失败 (${status})，请稍后重试`
}

let toastTimer = null
function showToast(message) {
  let container = document.getElementById('global-toast')
  if (!container) {
    container = document.createElement('div')
    container.id = 'global-toast'
    container.style.cssText = 'position:fixed;top:20px;left:50%;transform:translateX(-50%);z-index:99999;pointer-events:none;'
    document.body.appendChild(container)
  }
  container.innerHTML = `<div style="background:#ef4444;color:#fff;padding:10px 20px;border-radius:8px;font-size:14px;box-shadow:0 4px 12px rgba(0,0,0,0.15);pointer-events:auto;max-width:90vw;text-align:center;">${message}</div>`
  container.style.display = 'block'
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { container.style.display = 'none' }, 4000)
}

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      if (!window.location.pathname.includes('/login')) {
        showToast('登录已过期，请重新登录')
        setTimeout(() => { window.location.href = '/login' }, 1500)
      }
      return Promise.reject(err)
    }

    const message = extractErrorMessage(err)
    showToast(message)

    err.friendlyMessage = message
    return Promise.reject(err)
  }
)

export default api
