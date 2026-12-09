// @vitest-environment jsdom
// 화면 동작을 사용자가 보는 글자로 확인한다. API 는 fetch 를 경로별 응답표로 바꿔 끼운다.
import { cleanup, render, screen } from '@testing-library/react'
import userEvent, { type UserEvent } from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from '../src/App'
import type { LoggedInAccount } from '../src/auth'

type Answer = { status: number; body?: unknown }
type Routes = Record<string, Answer>

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const jiho: LoggedInAccount = { id: 1, login_id: 'jiho', role: 'user' }
const admin: LoggedInAccount = { id: 2, login_id: 'boss', role: 'admin' }
const NOT_LOGGED_IN: Answer = { status: 401, body: { reason: 'not_logged_in' } }

function answerFor(routes: Routes, key: string): Answer {
  const answer: Answer | undefined = routes[key]
  if (answer === undefined) throw new Error(`응답표에 없는 요청: ${key}`)
  return answer
}

function serve(routes: Routes): void {
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit): Promise<Response> => {
    const answer: Answer = answerFor(routes, `${init?.method ?? 'GET'} ${url}`)
    return new Response(answer.body === undefined ? null : JSON.stringify(answer.body), { status: answer.status })
  }))
}

async function logInAs(user: UserEvent, loginId: string, password: string): Promise<void> {
  await user.type(await screen.findByLabelText('아이디'), loginId)
  await user.type(screen.getByLabelText('비밀번호'), password)
  await user.click(screen.getByRole('button', { name: '로그인' }))
}

test('로그인하지 않으면 로그인 화면만 보인다', async () => {
  serve({ 'GET /api/auth/me': NOT_LOGGED_IN })
  render(<App />)

  expect(await screen.findByRole('button', { name: '로그인' })).toBeTruthy()
  expect(screen.queryByRole('button', { name: '전략' })).toBeNull()
  expect(screen.queryByRole('button', { name: '로그아웃' })).toBeNull()
})

test('아이디나 비밀번호가 틀리면 안내가 보인다', async () => {
  serve({ 'GET /api/auth/me': NOT_LOGGED_IN, 'POST /api/auth/login': { status: 401, body: { reason: 'wrong_credentials' } } })
  render(<App />)

  await logInAs(userEvent.setup(), 'jiho', 'wrong')

  expect((await screen.findByRole('alert')).textContent).toBe('아이디 또는 비밀번호가 맞지 않습니다')
  expect(screen.queryByRole('button', { name: '전략' })).toBeNull()
})

test('로그인하면 메뉴와 아이디·역할이 보이고, 사용자에게는 "관리"가 없다', async () => {
  serve({ 'GET /api/auth/me': NOT_LOGGED_IN, 'POST /api/auth/login': { status: 200, body: jiho } })
  render(<App />)

  await logInAs(userEvent.setup(), 'jiho', 'pw')

  for (const label of ['전략', '실행 기록', '연결 설정']) expect(await screen.findByRole('button', { name: label })).toBeTruthy()
  expect(screen.getByText('jiho')).toBeTruthy()
  expect(screen.getByText('사용자')).toBeTruthy()
  expect(screen.queryByRole('button', { name: '관리' })).toBeNull()
})

test('관리자에게는 "관리"가 보인다', async () => {
  serve({ 'GET /api/auth/me': { status: 200, body: admin } })
  render(<App />)

  expect(await screen.findByRole('button', { name: '관리' })).toBeTruthy()
  expect(screen.getByText('관리자')).toBeTruthy()
})

test('로그아웃하면 로그인 화면으로 간다', async () => {
  serve({ 'GET /api/auth/me': { status: 200, body: jiho }, 'POST /api/auth/logout': { status: 204 } })
  render(<App />)

  await userEvent.setup().click(await screen.findByRole('button', { name: '로그아웃' }))

  expect(await screen.findByRole('button', { name: '로그인' })).toBeTruthy()
  expect(screen.queryByRole('button', { name: '전략' })).toBeNull()
})

test('로그아웃이 실패하면 안내가 보이고 메뉴 화면에 남는다', async () => {
  serve({ 'GET /api/auth/me': { status: 200, body: jiho }, 'POST /api/auth/logout': { status: 500 } })
  render(<App />)

  await userEvent.setup().click(await screen.findByRole('button', { name: '로그아웃' }))

  expect((await screen.findByRole('alert')).textContent).toBe('로그아웃하지 못했습니다. (서버 응답 500)')
  expect(screen.getByRole('button', { name: '전략' })).toBeTruthy()
})

test('잠긴 계정으로 로그인하면 남은 시간이 분 단위로 보인다', async (): Promise<void> => {
  serve({ 'GET /api/auth/me': NOT_LOGGED_IN, 'POST /api/auth/login': { status: 423, body: { reason: 'locked', retry_after_seconds: 541 } } })
  render(<App />)

  await logInAs(userEvent.setup(), 'jiho', 'pw')

  expect((await screen.findByRole('alert')).textContent).toBe('로그인이 잠겼습니다. 10분 뒤에 다시 시도해 주세요')
  expect(screen.queryByRole('button', { name: '전략' })).toBeNull()
})
