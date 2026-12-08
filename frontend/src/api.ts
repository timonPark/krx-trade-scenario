// 백엔드와의 약속은 /api 아래의 HTTP API 와 SSE 뿐이다.
export type Health = { status: string; dry_run: boolean }

export async function getHealth(): Promise<Health> {
  const response = await fetch('/api/health')
  if (!response.ok) throw new Error(`서버 응답 ${response.status}`)
  return response.json()
}
