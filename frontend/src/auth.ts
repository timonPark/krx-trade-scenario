// 로그인, 로그아웃, 내 계정. 세션은 서버가 HttpOnly 쿠키로 들고, 화면은 쿠키를 읽지 않는다.
import type { components } from './api-types.gen'
import { getJsonOrNull, postWithoutBody, send, type Result } from './api'

export type LoggedInAccount = components['schemas']['LoggedInAccount']
type LoginRequest = components['schemas']['LoginRequest']
export type LoginResult = { kind: 'ok'; account: LoggedInAccount } | { kind: 'refused'; message: string }

const REFUSAL_MESSAGES: Record<string, string> = {
  wrong_credentials: '아이디 또는 비밀번호가 맞지 않습니다',
  suspended: '정지된 계정입니다',
}

export async function logIn(loginId: string, password: string): Promise<LoginResult> {
  const request: LoginRequest = { login_id: loginId, password }
  const result: Result<LoggedInAccount> = await send<LoggedInAccount>('POST', '/api/auth/login', request, REFUSAL_MESSAGES)
  return result.kind === 'ok' ? { kind: 'ok', account: result.body } : result
}

// 로그인하지 않았거나(401) 정지된 계정(403)이면 null.
export function fetchMe(): Promise<LoggedInAccount | null> {
  return getJsonOrNull<LoggedInAccount>('/api/auth/me', [401, 403])
}

export function logOut(): Promise<void> {
  return postWithoutBody('/api/auth/logout')
}
