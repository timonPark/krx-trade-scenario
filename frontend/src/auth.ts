// 로그인, 로그아웃, 내 계정. 세션은 서버가 HttpOnly 쿠키로 들고, 화면은 쿠키를 읽지 않는다.
import type { components } from './api-types.gen'

export type LoggedInAccount = components['schemas']['LoggedInAccount']
type LoginRequest = components['schemas']['LoginRequest']
type Refusal = components['schemas']['Refusal']
type Locked = components['schemas']['Locked']
export type LoginResult = { kind: 'ok'; account: LoggedInAccount } | { kind: 'refused'; message: string }

const REFUSAL_MESSAGES: Record<string, string> = {
  wrong_credentials: '아이디 또는 비밀번호가 맞지 않습니다',
  suspended: '정지된 계정입니다',
}

export function lockedMessage(body: Locked): string {
  const minutes: number = Math.ceil(body.retry_after_seconds / 60)
  return `로그인이 잠겼습니다. ${minutes}분 뒤에 다시 시도해 주세요`
}

async function refusalMessage(response: Response): Promise<string> {
  const body: Refusal | Locked | null = await response.json().catch(() => null)
  if (body?.reason === 'locked' && 'retry_after_seconds' in body) return lockedMessage(body)
  return REFUSAL_MESSAGES[body?.reason ?? ''] ?? `서버 응답 ${response.status}`
}

function postLogin(request: LoginRequest): Promise<Response> {
  return fetch('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })
}

export async function logIn(loginId: string, password: string): Promise<LoginResult> {
  const response: Response | null = await postLogin({ login_id: loginId, password }).catch(() => null)
  if (response === null) return { kind: 'refused', message: '서버에 연결하지 못했습니다' }
  if (!response.ok) return { kind: 'refused', message: await refusalMessage(response) }
  return { kind: 'ok', account: (await response.json()) as LoggedInAccount }
}

export async function fetchMe(): Promise<LoggedInAccount | null> {
  const response: Response = await fetch('/api/auth/me')
  if (response.status === 401 || response.status === 403) return null
  if (!response.ok) throw new Error(`서버 응답 ${response.status}`)
  return (await response.json()) as LoggedInAccount
}

export async function logOut(): Promise<void> {
  const response: Response = await fetch('/api/auth/logout', { method: 'POST' })
  if (!response.ok) throw new Error(`서버 응답 ${response.status}`)
}
