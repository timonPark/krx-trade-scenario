// 화면이 서버 API 를 부르는 유일한 곳. 거절은 reason 을 문구로 바꾸고, 잠김은 남은 시간을 알린다.
import type { components } from './api-types.gen'

type Refusal = components['schemas']['Refusal']
type Locked = components['schemas']['Locked']
export type Result<T> = { kind: 'ok'; body: T } | { kind: 'refused'; message: string }

const UNREACHABLE_MESSAGE: string = '서버에 연결하지 못했습니다'

function lockedMessage(body: Locked): string {
  const minutes: number = Math.ceil(body.retry_after_seconds / 60)
  return `로그인이 잠겼습니다. ${minutes}분 뒤에 다시 시도해 주세요`
}

async function refusalMessage(response: Response, messages: Record<string, string>): Promise<string> {
  const body: Refusal | Locked | null = await response.json().catch(() => null)
  if (body?.reason === 'locked' && 'retry_after_seconds' in body) return lockedMessage(body)
  return messages[body?.reason ?? ''] ?? `서버 응답 ${response.status}`
}

// JSON 본문을 보낸다 (body 가 null 이면 본문 없이). 거절되면 messages 의 문구를, 닿지 못하면 연결 실패 문구를 돌려준다.
export async function send<T>(method: string, url: string, body: object | null, messages: Record<string, string>): Promise<Result<T>> {
  const init: RequestInit = body === null ? { method } : { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
  const response: Response | null = await fetch(url, init).catch(() => null)
  if (response === null) return { kind: 'refused', message: UNREACHABLE_MESSAGE }
  if (!response.ok) return { kind: 'refused', message: await refusalMessage(response, messages) }
  return { kind: 'ok', body: (await response.json()) as T }
}

// 읽는다. nullStatuses 의 상태면 null 이고, 그 밖의 실패는 "서버 응답 N" 오류를 던진다.
export async function getJsonOrNull<T>(url: string, nullStatuses: number[]): Promise<T | null> {
  const response: Response = await fetch(url)
  if (nullStatuses.includes(response.status)) return null
  if (!response.ok) throw new Error(`서버 응답 ${response.status}`)
  return (await response.json()) as T
}

export async function getJson<T>(url: string): Promise<T> {
  return (await getJsonOrNull<T>(url, [])) as T
}

// 본문 없이 POST 를 보낸다 (로그아웃). 성공이면 본문을 읽지 않고, 실패면 "서버 응답 N" 오류를 던진다.
export async function postWithoutBody(url: string): Promise<void> {
  const response: Response = await fetch(url, { method: 'POST' })
  if (!response.ok) throw new Error(`서버 응답 ${response.status}`)
}
