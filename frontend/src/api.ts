// 백엔드와의 약속은 /api 아래의 HTTP API 와 SSE 뿐이다.
// 응답 타입은 손으로 적지 않고 api-types.gen.ts 에서 가져온다 (npm run gen:api 가 만든다).
import type { components } from './api-types.gen'

export type Health = components['schemas']['Health']

export async function getHealth(): Promise<Health> {
  const response: Response = await fetch('/api/health')
  if (!response.ok) throw new Error(`서버 응답 ${response.status}`)
  return response.json() as Promise<Health>
}
