import { expect, test } from 'vitest'
import { menuFor, roleLabel } from '../src/menu'

test('사용자에게는 전략, 실행 기록, 연결 설정이 보인다', () => {
  expect(menuFor('user').map((item) => item.label)).toEqual(['전략', '실행 기록', '연결 설정'])
})

test('관리자에게는 관리가 더 보인다', () => {
  expect(menuFor('admin').map((item) => item.label)).toEqual(['전략', '실행 기록', '연결 설정', '관리'])
})

test('역할은 한글로 보인다', () => {
  expect(roleLabel('user')).toBe('사용자')
  expect(roleLabel('admin')).toBe('관리자')
})
