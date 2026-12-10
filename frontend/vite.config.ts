import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// 포트는 이 PC 의 다른 프로젝트와 겹치지 않게 고정한다: 백엔드 8200, 화면 개발 8201, 빌드 미리보기 8202.
// strictPort 라서 포트가 이미 쓰이고 있으면 다른 포트로 옮겨 가지 않고 멈춘다.
const BACKEND = 'http://127.0.0.1:8200'
// localhost 는 ::1 로 먼저 풀려 Vite 가 IPv6 에만 듣는다. scripts/dev-servers.sh 가 확인하는 127.0.0.1 에 묶는다.
const HOST: string = '127.0.0.1'

export default defineConfig({
  plugins: [react()],
  server: {
    host: HOST,
    port: 8201,
    strictPort: true,
    // 개발 중에는 /api 를 백엔드로 넘긴다. 실제로 쓸 때는 백엔드가 dist 를 같은 주소에서 내준다.
    proxy: { '/api': BACKEND },
  },
  preview: { host: HOST, port: 8202, strictPort: true, proxy: { '/api': BACKEND } },
  test: { include: ['tests/**/*.test.ts', 'tests/**/*.test.tsx'] },
})
