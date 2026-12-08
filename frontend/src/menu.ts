// 왼쪽 메뉴. 뒤의 이슈가 각 자리에 화면을 넣는다.
import type { LoggedInAccount } from './auth'

export type Role = LoggedInAccount['role']
export type PageKey = 'strategies' | 'history' | 'connection' | 'admin'
export type MenuItem = { key: PageKey; label: string }

const COMMON_MENU: MenuItem[] = [
  { key: 'strategies', label: '전략' },
  { key: 'history', label: '실행 기록' },
  { key: 'connection', label: '연결 설정' },
]

export function menuFor(role: Role): MenuItem[] {
  return role === 'admin' ? [...COMMON_MENU, { key: 'admin', label: '관리' }] : COMMON_MENU
}

export function roleLabel(role: Role): string {
  return role === 'admin' ? '관리자' : '사용자'
}
