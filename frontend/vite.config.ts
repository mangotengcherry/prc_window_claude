import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 개발 서버: /api 와 /health 요청을 FastAPI(localhost:8001)로 프록시한다.
// → 프론트 코드는 그냥 fetch('/api/...') 만 쓰면 된다(CORS/주소 신경 X).
// 포트는 Codex 버전과 겹치지 않게 claude_ver = 백엔드 8001 / 프론트 5175.
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5175,
    proxy: {
      '/api': 'http://localhost:8001',
      '/health': 'http://localhost:8001',
    },
  },
})
