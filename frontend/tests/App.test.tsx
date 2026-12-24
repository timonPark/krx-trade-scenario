// @vitest-environment jsdom
// 화면 동작을 사용자가 보는 글자로 확인한다. API 는 fetch 를 경로별 응답표로 바꿔 끼운다.
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent, { type UserEvent } from '@testing-library/user-event'
import { afterEach, expect, test, vi, type Mock } from 'vitest'
import App from '../src/App'
import type { LoggedInAccount } from '../src/auth'
import type { Connection } from '../src/connection'
import type { components } from '../src/api-types.gen'
import type { TossAccountOption } from '../src/toss'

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

// 전략 화면은 열릴 때마다 요청할 수 있는지와 가장 최근 요청을 먼저 묻는다.
const REQUEST_READY: Routes = {
  'GET /api/strategy-requests/ready': { status: 200, body: { ready: true } },
  'GET /api/strategy-requests/latest': { status: 200, body: null },
}

function serve(routes: Routes): void {
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit): Promise<Response> => {
    const answer: Answer = answerFor({ ...REQUEST_READY, ...routes }, `${init?.method ?? 'GET'} ${url}`)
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

const NOT_CONNECTED: Connection = {
  toss: { connected: false, brokerage_account: null },
  telegram: { connected: false },
  ip: { address: null, allowed: null, checked_at: null },
}
const TELEGRAM_CONNECTED: Connection = { ...NOT_CONNECTED, telegram: { connected: true } }
const SAVED_PLACEHOLDER: string = '저장됨 · 다시 볼 수 없고 교체만 됩니다'

async function openConnection(user: UserEvent, routes: Routes): Promise<HTMLElement> {
  serve({ 'GET /api/auth/me': { status: 200, body: jiho }, ...routes })
  render(<App />)
  await user.click(await screen.findByRole('button', { name: '연결 설정' }))
  return screen.findByRole('region', { name: '텔레그램 알림' })
}

async function fillTelegram(user: UserEvent, card: HTMLElement, botToken: string, chatId: string): Promise<void> {
  if (botToken) await user.type(within(card).getByLabelText('봇 토큰'), botToken)
  if (chatId) await user.type(within(card).getByLabelText('대화방 ID'), chatId)
  await user.click(within(card).getByRole('button', { name: '저장하고 시험 메시지 보내기' }))
}

function inputOf(card: HTMLElement, label: string): HTMLInputElement {
  return within(card).getByLabelText(label) as HTMLInputElement
}

test('연결 설정에는 안내 문구가 있고, 처음에는 텔레그램이 "미입력"이다', async () => {
  const card: HTMLElement = await openConnection(userEvent.setup(), { 'GET /api/connection': { status: 200, body: NOT_CONNECTED } })

  expect(screen.getByText('처음 로그인하면 본인의 토스증권 키와 텔레그램을 직접 넣습니다. 이 정보는 관리자도 볼 수 없습니다.')).toBeTruthy()
  expect(within(card).getByText('미입력')).toBeTruthy()
  expect(screen.getByRole('region', { name: '토스증권 Open API' })).toBeTruthy()
  expect(screen.getByRole('region', { name: '이 PC 의 IP' })).toBeTruthy()
})

test('텔레그램을 저장하면 "연결됨"이 되고 입력 칸이 비며 다시 보여 주지 않는다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openConnection(user, {
    'GET /api/connection': { status: 200, body: NOT_CONNECTED },
    'PUT /api/connection/telegram': { status: 200, body: { connected: true } },
  })

  await fillTelegram(user, card, ' 123456:token ', '987654321 ')

  expect(await within(card).findByText('연결됨')).toBeTruthy()
  expect(sentBody('PUT', '/api/connection/telegram')).toEqual({ bot_token: '123456:token', chat_id: '987654321' })
  expect(within(card).getByText('시험 메시지를 보냈습니다. 휴대폰에서 확인해 주세요.')).toBeTruthy()
  expect(inputOf(card, '봇 토큰').value).toBe('')
  expect(inputOf(card, '대화방 ID').placeholder).toBe(SAVED_PLACEHOLDER)
})

test('이미 저장했으면 "연결됨"과 "저장됨" 안내가 보인다', async () => {
  const card: HTMLElement = await openConnection(userEvent.setup(), { 'GET /api/connection': { status: 200, body: TELEGRAM_CONNECTED } })

  expect(within(card).getByText('연결됨')).toBeTruthy()
  expect(inputOf(card, '봇 토큰').placeholder).toBe(SAVED_PLACEHOLDER)
})

test.each([
  [422, 'invalid_token', '봇 토큰이 맞지 않습니다'],
  [422, 'chat_not_found', '대화방을 찾을 수 없습니다'],
  [502, 'unreachable', '텔레그램에 연결하지 못했습니다'],
])('텔레그램 저장이 %i %s 로 실패하면 이유가 보이고 넣은 값이 남는다', async (status: number, reason: string, message: string): Promise<void> => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openConnection(user, {
    'GET /api/connection': { status: 200, body: NOT_CONNECTED },
    'PUT /api/connection/telegram': { status, body: { reason } },
  })

  await fillTelegram(user, card, '123456:token', '987654321')

  expect((await within(card).findByRole('alert')).textContent).toBe(message)
  expect(within(card).getByText('미입력')).toBeTruthy()
  expect(inputOf(card, '봇 토큰').value).toBe('123456:token')
  expect(inputOf(card, '대화방 ID').value).toBe('987654321')
})

test('텔레그램의 두 칸 가운데 하나가 비어 있으면 서버에 보내지 않고 안내한다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openConnection(user, { 'GET /api/connection': { status: 200, body: NOT_CONNECTED } })

  await fillTelegram(user, card, '123456:token', '')

  expect((await within(card).findByRole('alert')).textContent).toBe('봇 토큰과 대화방 ID 를 입력해 주세요')
})

function sentBody(method: string, url: string): unknown {
  const calls: [string, RequestInit | undefined][] = vi.mocked(fetch).mock.calls as [string, RequestInit | undefined][]
  const call: [string, RequestInit | undefined] | undefined = calls.find(([u, init]) => u === url && init?.method === method)
  return call ? JSON.parse(String(call[1]?.body)) : undefined
}

test('저장한 뒤 교체하다 실패하면 이유가 보이고 "연결됨"은 그대로다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openConnection(user, {
    'GET /api/connection': { status: 200, body: TELEGRAM_CONNECTED },
    'PUT /api/connection/telegram': { status: 422, body: { reason: 'invalid_token' } },
  })

  await fillTelegram(user, card, '123456:token', '987654321')

  expect((await within(card).findByRole('alert')).textContent).toBe('봇 토큰이 맞지 않습니다')
  expect(within(card).getByText('연결됨')).toBeTruthy()
})

test('연결 상태를 불러오지 못하면 안내가 보인다', async () => {
  serve({ 'GET /api/auth/me': { status: 200, body: jiho }, 'GET /api/connection': { status: 500 } })
  render(<App />)

  await userEvent.setup().click(await screen.findByRole('button', { name: '연결 설정' }))

  expect((await screen.findByRole('alert')).textContent).toBe('연결 상태를 불러오지 못했습니다. (서버 응답 500)')
})

test('저장 요청이 서버에 닿지 못하면 안내가 보인다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openConnection(user, { 'GET /api/connection': { status: 200, body: NOT_CONNECTED } })
  vi.mocked(fetch).mockRejectedValueOnce(new TypeError('Failed to fetch'))

  await fillTelegram(user, card, '123456:token', '987654321')

  expect((await within(card).findByRole('alert')).textContent).toBe('서버에 연결하지 못했습니다')
})

const TOSS_CONNECTED: Connection = { ...NOT_CONNECTED, toss: { connected: true, brokerage_account: '*******8901' } }
const FIRST_OPTION: TossAccountOption = { account_ref: '1', brokerage_account: '*******8901', kind: 'BROKERAGE' }
const SECOND_OPTION: TossAccountOption = { account_ref: '3', brokerage_account: '*******2109', kind: 'BROKERAGE' }

async function openTossCard(user: UserEvent, routes: Routes): Promise<HTMLElement> {
  await openConnection(user, routes)
  return screen.getByRole('region', { name: '토스증권 Open API' })
}

async function fillToss(user: UserEvent, card: HTMLElement, clientId: string = 'tsck_live_id', password: string = 'pw-1234'): Promise<void> {
  if (clientId) await user.type(inputOf(card, 'client_id'), clientId)
  await user.type(inputOf(card, 'client_secret'), 'secret')
  if (password) await user.type(inputOf(card, '현재 비밀번호 (키를 암호화하는 데 씁니다)'), password)
  await user.click(within(card).getByRole('button', { name: '저장하고 연결 확인' }))
}

function tossRoutes(accounts: TossAccountOption[], save: Answer = { status: 200, body: TOSS_CONNECTED.toss }): Routes {
  return {
    'GET /api/connection': { status: 200, body: NOT_CONNECTED },
    'POST /api/connection/toss/accounts': { status: 200, body: { accounts } },
    'PUT /api/connection/toss': save,
  }
}

test('토스 키를 저장해 두었으면 "연결됨"과 가린 계좌번호가 보인다', async () => {
  const card: HTMLElement = await openTossCard(userEvent.setup(), { 'GET /api/connection': { status: 200, body: TOSS_CONNECTED } })

  expect(within(card).getByText('연결됨')).toBeTruthy()
  expect(within(card).getByText('*******8901')).toBeTruthy()
  expect(inputOf(card, 'client_secret').placeholder).toBe(SAVED_PLACEHOLDER)
})

test('계좌가 하나면 고르는 단계 없이 저장되고 입력 칸이 빈다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, tossRoutes([FIRST_OPTION]))

  await fillToss(user, card, ' tsck_live_id ')

  expect(await within(card).findByText('연결됨')).toBeTruthy()
  expect(within(card).getByText('*******8901')).toBeTruthy()
  expect(sentBody('POST', '/api/connection/toss/accounts')).toEqual({ client_id: 'tsck_live_id', client_secret: 'secret', password: 'pw-1234' })
  expect(sentBody('PUT', '/api/connection/toss')).toEqual({ client_id: 'tsck_live_id', client_secret: 'secret', password: 'pw-1234', account_ref: '1' })
  expect(within(card).queryByRole('radio')).toBeNull()
  for (const label of ['client_id', 'client_secret', '현재 비밀번호 (키를 암호화하는 데 씁니다)']) expect(inputOf(card, label).value).toBe('')
})

test('계좌가 여럿이면 목록에서 고른 계좌로 저장한다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, tossRoutes([FIRST_OPTION, SECOND_OPTION], { status: 200, body: { connected: true, brokerage_account: '*******2109' } }))

  await fillToss(user, card)
  await user.click(await within(card).findByRole('radio', { name: '*******2109 · BROKERAGE' }))
  expect(sentBody('PUT', '/api/connection/toss')).toBeUndefined()
  await user.click(within(card).getByRole('button', { name: '이 계좌로 저장' }))

  expect(await within(card).findByText('연결됨')).toBeTruthy()
  expect(sentBody('PUT', '/api/connection/toss')).toMatchObject({ account_ref: '3' })
  expect(within(card).queryByRole('radio')).toBeNull()
})

test.each([
  [403, 'wrong_password', '비밀번호가 맞지 않습니다'],
  [422, 'invalid_key', '토스증권이 이 키를 받지 않습니다'],
  [422, 'ip_not_allowed', '토스증권이 이 PC 의 IP 를 허용하지 않습니다. 토스증권에 이 PC 의 IP 를 등록한 뒤 다시 시도해 주세요'],
  [422, 'no_account', '주문할 수 있는 계좌가 없습니다'],
  [502, 'unreachable', '토스증권에 연결하지 못했습니다'],
])('토스 연결이 %i %s 로 실패하면 이유가 보이고 연결 설정에 머문다', async (status: number, reason: string, message: string): Promise<void> => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, { ...tossRoutes([]), 'POST /api/connection/toss/accounts': { status, body: { reason } } })

  await fillToss(user, card)

  expect((await within(card).findByRole('alert')).textContent).toBe(message)
  expect(within(card).getByText('미입력')).toBeTruthy()
  expect(inputOf(card, 'client_id').value).toBe('tsck_live_id')
  expect(screen.queryByRole('button', { name: '로그인' })).toBeNull()
})

test('잠긴 계정이면 남은 시간이 보인다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, { ...tossRoutes([]), 'POST /api/connection/toss/accounts': { status: 423, body: { reason: 'locked', retry_after_seconds: 300 } } })

  await fillToss(user, card)

  expect((await within(card).findByRole('alert')).textContent).toBe('로그인이 잠겼습니다. 5분 뒤에 다시 시도해 주세요')
})

const BUYING_POWER_PASSWORD: string = '현재 비밀번호 (금액을 볼 때마다 넣습니다)'

async function askBuyingPower(user: UserEvent, routes: Routes, password: string = 'pw-1234'): Promise<HTMLElement> {
  const card: HTMLElement = await openTossCard(user, { 'GET /api/connection': { status: 200, body: TOSS_CONNECTED }, ...routes })
  if (password) await user.type(inputOf(card, BUYING_POWER_PASSWORD), password)
  await user.click(within(card).getByRole('button', { name: '매수 가능 금액 보기' }))
  return card
}

test('현재 비밀번호를 넣고 누르면 매수 가능 금액과 기준 시각이 보이고 비밀번호 칸이 빈다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await askBuyingPower(user, { 'POST /api/account/buying-power': { status: 200, body: { amount: 3000000, checked_at: '2026-12-12T05:05:00Z' } } })

  expect(await within(card).findByText('매수 가능 금액 3,000,000원 · 14:05 기준')).toBeTruthy()
  expect(sentBody('POST', '/api/account/buying-power')).toEqual({ password: 'pw-1234' })
  expect(inputOf(card, BUYING_POWER_PASSWORD).value).toBe('')
})

test.each([
  [403, { reason: 'wrong_password' }, '비밀번호가 맞지 않습니다'],
  [409, { reason: 'no_toss_key' }, '토스 키를 먼저 넣어 주세요'],
  [422, { reason: 'invalid_key' }, '토스 키가 더는 유효하지 않습니다. 키를 다시 넣어 주세요'],
  [422, { reason: 'ip_not_allowed' }, '토스증권이 이 PC 의 IP 를 허용하지 않습니다. 토스증권에 이 PC 의 IP 를 등록한 뒤 다시 시도해 주세요'],
  [502, { reason: 'unreachable' }, '토스증권에 연결하지 못했습니다'],
  [423, { reason: 'locked', retry_after_seconds: 300 }, '로그인이 잠겼습니다. 5분 뒤에 다시 시도해 주세요'],
])('매수 가능 금액이 %i 로 실패하면 이유가 보인다', async (status: number, body: object, message: string): Promise<void> => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await askBuyingPower(user, { 'POST /api/account/buying-power': { status, body } })

  expect((await within(card).findByRole('alert')).textContent).toBe(message)
  expect(within(card).queryByText(/원 · .* 기준/)).toBeNull()
})

test('금액을 본 뒤 다시 실패하면 앞의 금액이 사라진다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await askBuyingPower(user, { 'POST /api/account/buying-power': { status: 200, body: { amount: 3000000, checked_at: '2026-12-12T05:05:00Z' } } })
  await within(card).findByText('매수 가능 금액 3,000,000원 · 14:05 기준')
  serve({ 'GET /api/auth/me': { status: 200, body: jiho }, 'POST /api/account/buying-power': { status: 502, body: { reason: 'unreachable' } } })

  await user.type(inputOf(card, BUYING_POWER_PASSWORD), 'pw-1234')
  await user.click(within(card).getByRole('button', { name: '매수 가능 금액 보기' }))

  expect((await within(card).findByRole('alert')).textContent).toBe('토스증권에 연결하지 못했습니다')
  expect(within(card).queryByText(/원 · .* 기준/)).toBeNull()
})

test('금액을 본 뒤 다른 계좌로 다시 저장하면 앞 계좌의 금액이 사라진다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await askBuyingPower(user, {
    'POST /api/account/buying-power': { status: 200, body: { amount: 3000000, checked_at: '2026-12-12T05:05:00Z' } },
    'POST /api/connection/toss/accounts': { status: 200, body: { accounts: [SECOND_OPTION] } },
    'PUT /api/connection/toss': { status: 200, body: { connected: true, brokerage_account: '*******2109' } },
  })
  await within(card).findByText('매수 가능 금액 3,000,000원 · 14:05 기준')

  await fillToss(user, card)

  expect(await within(card).findByText('*******2109')).toBeTruthy()
  expect(within(card).queryByText(/원 · .* 기준/)).toBeNull()
})

test('비밀번호 없이 누르면 서버에 보내지 않고 안내한다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await askBuyingPower(user, {}, '')

  expect((await within(card).findByRole('alert')).textContent).toBe('현재 비밀번호를 입력해 주세요')
  expect(sentBody('POST', '/api/account/buying-power')).toBeUndefined()
})

test('토스 키를 넣지 않았으면 매수 가능 금액 줄이 보이지 않는다', async () => {
  const card: HTMLElement = await openTossCard(userEvent.setup(), tossRoutes([]))

  expect(within(card).queryByRole('button', { name: '매수 가능 금액 보기' })).toBeNull()
})

test('토스 키를 저장하면 매수 가능 금액 줄이 나타난다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, tossRoutes([FIRST_OPTION]))

  await fillToss(user, card)

  expect(await within(card).findByRole('button', { name: '매수 가능 금액 보기' })).toBeTruthy()
})

test('토스의 세 칸 가운데 하나가 비어 있으면 서버에 보내지 않고 안내한다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, tossRoutes([FIRST_OPTION]))

  await fillToss(user, card, 'tsck_live_id', '')

  expect((await within(card).findByRole('alert')).textContent).toBe('토스 키와 현재 비밀번호를 입력해 주세요')
  expect(sentBody('POST', '/api/connection/toss/accounts')).toBeUndefined()
})

test('계좌를 고른 뒤 저장이 거절되면 이유가 보인다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, tossRoutes([FIRST_OPTION, SECOND_OPTION], { status: 422, body: { reason: 'unknown_account' } }))

  await fillToss(user, card)
  await user.click(await within(card).findByRole('radio', { name: '*******2109 · BROKERAGE' }))
  await user.click(within(card).getByRole('button', { name: '이 계좌로 저장' }))

  expect((await within(card).findByRole('alert')).textContent).toBe('고른 계좌가 토스증권의 계좌 목록에 없습니다')
  expect(within(card).getByText('미입력')).toBeTruthy()
})

test('저장한 뒤 교체하다 실패하면 이유가 보이고 "연결됨"과 계좌는 그대로다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, { ...tossRoutes([FIRST_OPTION], { status: 422, body: { reason: 'invalid_key' } }), 'GET /api/connection': { status: 200, body: TOSS_CONNECTED } })

  await fillToss(user, card)

  expect((await within(card).findByRole('alert')).textContent).toBe('토스증권이 이 키를 받지 않습니다')
  expect(within(card).getByText('연결됨')).toBeTruthy()
  expect(within(card).getByText('*******8901')).toBeTruthy()
})

test('계좌 목록을 받은 뒤 키를 고치면 앞의 목록이 사라진다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, tossRoutes([FIRST_OPTION, SECOND_OPTION]))

  await fillToss(user, card)
  expect(await within(card).findAllByRole('radio')).toHaveLength(2)
  await user.type(inputOf(card, 'client_secret'), '-new')

  expect(within(card).queryByRole('radio')).toBeNull()
})

test('다시 눌러 거절되면 앞의 계좌 목록이 남지 않는다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, tossRoutes([FIRST_OPTION, SECOND_OPTION]))
  await fillToss(user, card)
  await within(card).findAllByRole('radio')
  serve({ 'GET /api/auth/me': { status: 200, body: jiho }, 'POST /api/connection/toss/accounts': { status: 403, body: { reason: 'wrong_password' } } })

  await user.click(within(card).getByRole('button', { name: '저장하고 연결 확인' }))

  expect((await within(card).findByRole('alert')).textContent).toBe('비밀번호가 맞지 않습니다')
  expect(within(card).queryByRole('radio')).toBeNull()
})

const ALLOWED_IP: Connection['ip'] = { address: '203.0.113.7', allowed: true, checked_at: '2026-12-10T05:05:00Z' }
const DENIED_IP: Connection['ip'] = { address: '203.0.113.7', allowed: false, checked_at: '2026-12-10T06:30:00Z' }
const IP_ALLOWED_TEXT: string = '토스가 이 IP 의 호출을 받습니다'
const IP_DENIED_TEXT: string = '토스가 이 IP 의 호출을 받지 않습니다. 토스증권에 이 IP 를 등록해 주세요'

async function openIpCard(user: UserEvent, routes: Routes): Promise<HTMLElement> {
  await openConnection(user, routes)
  return screen.getByRole('region', { name: '이 PC 의 IP' })
}

async function checkIp(user: UserEvent, card: HTMLElement, password: string = 'pw-1234'): Promise<void> {
  if (password) await user.type(inputOf(card, '현재 비밀번호'), password)
  await user.click(within(card).getByRole('button', { name: '토스 허용 여부 확인' }))
}

test('토스 키가 없으면 IP 확인 버튼 대신 안내가 보인다', async () => {
  const card: HTMLElement = await openIpCard(userEvent.setup(), { 'GET /api/connection': { status: 200, body: NOT_CONNECTED } })

  expect(within(card).getByText('토스 키를 먼저 넣어 주세요')).toBeTruthy()
  expect(within(card).queryByRole('button', { name: '토스 허용 여부 확인' })).toBeNull()
})

test('마지막 확인 결과가 공인 IP 와 확인한 시각(한국 시각)과 함께 보인다', async () => {
  const card: HTMLElement = await openIpCard(userEvent.setup(), { 'GET /api/connection': { status: 200, body: { ...TOSS_CONNECTED, ip: ALLOWED_IP } } })

  expect(within(card).getByText(IP_ALLOWED_TEXT)).toBeTruthy()
  expect(within(card).getByText('203.0.113.7')).toBeTruthy()
  expect(within(card).getByText('2026-12-10 14:05')).toBeTruthy()
})

test.each([
  [ALLOWED_IP, IP_ALLOWED_TEXT],
  [DENIED_IP, IP_DENIED_TEXT],
])('확인하면 결과가 보인다 (%o)', async (ip: Connection['ip'], text: string): Promise<void> => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openIpCard(user, { 'GET /api/connection': { status: 200, body: TOSS_CONNECTED }, 'POST /api/connection/ip-check': { status: 200, body: ip } })

  await checkIp(user, card)

  expect(await within(card).findByText(text)).toBeTruthy()
  expect(within(card).getByText('203.0.113.7')).toBeTruthy()
  expect(sentBody('POST', '/api/connection/ip-check')).toEqual({ password: 'pw-1234' })
  expect(inputOf(card, '현재 비밀번호').value).toBe('')
})

test('공인 IP 를 알아내지 못했으면 허용 여부만 보인다', async () => {
  const card: HTMLElement = await openIpCard(userEvent.setup(), { 'GET /api/connection': { status: 200, body: { ...TOSS_CONNECTED, ip: { ...ALLOWED_IP, address: null } } } })

  expect(within(card).getByText(IP_ALLOWED_TEXT)).toBeTruthy()
  expect(within(card).queryByText('현재 공인 IP', { exact: false })).toBeNull()
})

test.each([
  [502, { reason: 'unreachable' }, '토스증권에 연결하지 못했습니다'],
  [422, { reason: 'invalid_key' }, '토스 키가 더는 유효하지 않습니다. 키를 다시 넣어 주세요'],
  [403, { reason: 'wrong_password' }, '비밀번호가 맞지 않습니다'],
  [423, { reason: 'locked', retry_after_seconds: 60 }, '로그인이 잠겼습니다. 1분 뒤에 다시 시도해 주세요'],
])('확인하지 못하면(%i) 이유가 보이고 전의 결과는 그대로다', async (status: number, body: object, message: string): Promise<void> => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openIpCard(user, { 'GET /api/connection': { status: 200, body: { ...TOSS_CONNECTED, ip: ALLOWED_IP } }, 'POST /api/connection/ip-check': { status, body } })

  await checkIp(user, card)

  expect((await within(card).findByRole('alert')).textContent).toBe(message)
  expect(within(card).getByText(IP_ALLOWED_TEXT)).toBeTruthy()
  expect(within(card).getByText('2026-12-10 14:05')).toBeTruthy()
})

test('비밀번호를 넣지 않으면 서버에 보내지 않고 안내한다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openIpCard(user, { 'GET /api/connection': { status: 200, body: TOSS_CONNECTED } })

  await checkIp(user, card, '')

  expect((await within(card).findByRole('alert')).textContent).toBe('현재 비밀번호를 입력해 주세요')
  expect(sentBody('POST', '/api/connection/ip-check')).toBeUndefined()
})

test('토스 키를 저장하면 새로 고치지 않아도 IP 확인 버튼이 보인다', async () => {
  const user: UserEvent = userEvent.setup()
  const card: HTMLElement = await openTossCard(user, tossRoutes([FIRST_OPTION]))

  await fillToss(user, card)
  await within(card).findByText('연결됨')

  expect(within(screen.getByRole('region', { name: '이 PC 의 IP' })).getByRole('button', { name: '토스 허용 여부 확인' })).toBeTruthy()
})

test('로그인 응답을 읽지 못해도 로그인 버튼이 다시 눌린다', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string): Promise<Response> => {
    if (url === '/api/auth/me') return new Response(JSON.stringify(NOT_LOGGED_IN.body), { status: 401 })
    return new Response('<html>not json</html>', { status: 200 })
  }))
  render(<App />)

  await logInAs(userEvent.setup(), 'jiho', 'pw')

  await vi.waitFor(() => expect((screen.getByRole('button', { name: '로그인' }) as HTMLButtonElement).disabled).toBe(false))
})

test('로그인 요청을 기다리는 동안 버튼이 막히고, 끝나면 다시 보낼 수 있다', async () => {
  let release: (response: Response) => void = () => {}
  const fetchMock: Mock = vi.fn(async (url: string): Promise<Response> => {
    if (url === '/api/auth/me') return new Response(JSON.stringify(NOT_LOGGED_IN.body), { status: 401 })
    return new Promise<Response>((resolve) => { release = resolve })
  })
  vi.stubGlobal('fetch', fetchMock)
  render(<App />)
  const user: UserEvent = userEvent.setup()

  await logInAs(user, 'jiho', 'pw')
  const button: HTMLButtonElement = screen.getByRole('button', { name: '로그인' }) as HTMLButtonElement
  await vi.waitFor(() => expect(button.disabled).toBe(true))
  release(new Response(JSON.stringify({ reason: 'wrong_credentials' }), { status: 401 }))
  await vi.waitFor(() => expect(button.disabled).toBe(false))
  await user.click(button)

  expect(fetchMock.mock.calls.filter(([url]) => url === '/api/auth/login')).toHaveLength(2)
})

// 종목 자료 (전략 화면). 칸마다 따로 부르고 받는 대로 그린다. 토스 칸은 로그인할 때 풀어 둔 토스 키로 부른다.
type Schemas = components['schemas']
// 칸들을 한데 모은 시험 자료. stockRoutes 가 칸별 응답으로 나눈다.
type StockData = {
  name: string | null
  price: Schemas['StockPriceData']['price']
  daily: Schemas['DailyCandle'][]
  indicators: Schemas['Indicators']
  financials: Schemas['QuarterFinancials'][]
  disclosures: Schemas['Disclosure'][]
  flows: Schemas['DailyFlow'][]
  missing: Schemas['MissingItem'][]
}
const STOCK_BASE: string = 'GET /api/stocks/068270'
const PRICE_URL: string = `${STOCK_BASE}/price`
const DAILY_URL: string = `${STOCK_BASE}/daily`
const NO_INDICATORS: StockData['indicators'] = { ma5: null, ma20: null, ma60: null, ma120: null, rsi14: null, atr14: null, avg_trading_value_20: null }
const PRICE_DATA: StockData = { name: '셀트리온', price: { price: 100000, at: '2026-12-11T01:15:00Z' }, daily: [], indicators: NO_INDICATORS, financials: [], disclosures: [], flows: [], missing: [] }
const DAILY_ITEMS: string[] = ['daily', ...Object.keys(NO_INDICATORS)]

// missing 가운데 그 칸의 항목만 (재무는 "financials.2026Q3" 처럼 점 뒤가 붙는다).
function missingOf(data: StockData, items: string[]): StockData['missing'] {
  return data.missing.filter((m: Schemas['MissingItem']) => items.includes(m.item.split('.')[0]))
}

function stockRoutes(data: StockData): Routes {
  return {
    [`${STOCK_BASE}/name`]: { status: 200, body: { name: data.name, missing: missingOf(data, ['name']) } },
    [PRICE_URL]: { status: 200, body: { price: data.price, missing: missingOf(data, ['price']) } },
    [DAILY_URL]: { status: 200, body: { daily: data.daily, indicators: data.indicators, missing: missingOf(data, DAILY_ITEMS) } },
    [`${STOCK_BASE}/flows`]: { status: 200, body: { flows: data.flows, missing: missingOf(data, ['flows']) } },
    [`${STOCK_BASE}/dart`]: { status: 200, body: { financials: data.financials, disclosures: data.disclosures, missing: missingOf(data, ['financials', 'disclosures']) } },
  }
}

async function readStock(routes: Routes, stockCode: string = '068270'): Promise<void> {
  serve({ 'GET /api/auth/me': { status: 200, body: jiho }, ...routes })
  render(<App />)
  const user: UserEvent = userEvent.setup()
  await user.type(await screen.findByLabelText('종목코드'), stockCode)
  await user.click(screen.getByRole('button', { name: '자료 보기' }))
}

test('종목코드를 넣고 자료 보기를 누르면 현재가와 받은 시각(한국 시각)이 보인다', async () => {
  await readStock(stockRoutes(PRICE_DATA))

  expect(await screen.findByText('100,000원')).toBeTruthy()
  expect(screen.getByText('2026-12-11 10:15')).toBeTruthy()
  expect(screen.queryByText('받지 못한 자료')).toBeNull()
})

test.each([
  ['no_toss_key', '토스 키를 먼저 넣어 주세요'],
  ['toss_key_locked', '토스 키를 쓰려면 다시 로그인해 주세요'],
])('종목 자료가 409 %s 면 "%s" 가 보인다', async (reason: string, message: string) => {
  const refused: Answer = { status: 409, body: { reason } }
  await readStock({ ...stockRoutes({ ...PRICE_DATA, flows: FLOWS }), [`${STOCK_BASE}/name`]: refused, [PRICE_URL]: refused, [DAILY_URL]: refused })

  expect((await screen.findByRole('alert')).textContent).toBe(message)
  expect(await screen.findByRole('table', { name: '최근 5거래일 수급' })).toBeTruthy()
})

test('토스에 없는 종목이면 종목코드만 보이고 이유를 말한다', async () => {
  await readStock(stockRoutes({ ...PRICE_DATA, name: null, missing: [{ item: 'name', reason: 'stock_not_found' }] }))

  expect(await screen.findByText('종목 이름: 토스증권에 없는 종목입니다')).toBeTruthy()
  expect(screen.getByRole('heading', { name: '068270' })).toBeTruthy()
})

test('받지 못한 항목은 "받지 못한 자료" 아래에 이유와 함께 보이고 현재가는 비어 있다', async () => {
  const data: StockData = { ...PRICE_DATA, price: null, missing: [{ item: 'price', reason: 'unreachable' }] }
  await readStock(stockRoutes(data))

  expect(await screen.findByText('받지 못한 자료')).toBeTruthy()
  expect(screen.getByText('현재가: 토스증권에 연결하지 못했습니다')).toBeTruthy()
  expect(screen.queryByText(/원$/)).toBeNull()
})

// "abcdß" 는 대문자로 먼저 바꾸면 "ABCDSS" 6자리가 된다.
test.each(['06827', '0068-K', '00680가', 'abcdß'])('종목코드가 숫자와 영문 6자리가 아니면(%s) 서버에 보내지 않고 안내한다', async (stockCode: string) => {
  await readStock({}, stockCode)

  expect((await screen.findByRole('alert')).textContent).toBe('종목코드는 숫자와 영문 6자리입니다')
})

test('영문자가 든 종목코드를 소문자로 넣으면 대문자 코드의 자료를 받는다', async () => {
  const routes: Routes = Object.fromEntries(Object.entries(stockRoutes(PRICE_DATA)).map(([url, answer]) => [url.replace('068270', '00680K'), answer]))
  await readStock(routes, '00680k')

  expect(await screen.findByText('00680K 현재가')).toBeTruthy()
  expect(await screen.findByText('100,000원')).toBeTruthy()
})

test('종목코드 가운데에 소문자를 끼워 넣어도 넣은 자리에 차례대로 들어간다', async () => {
  const routes: Routes = Object.fromEntries(Object.entries(stockRoutes(PRICE_DATA)).map(([url, answer]) => [url.replace('068270', '0AB68K'), answer]))
  await readStock(routes, '068K')
  const user: UserEvent = userEvent.setup()

  await user.type(screen.getByLabelText('종목코드'), 'ab', { initialSelectionStart: 1, initialSelectionEnd: 1 })
  await user.click(screen.getByRole('button', { name: '자료 보기' }))

  expect(await screen.findByText('0AB68K 현재가')).toBeTruthy()
})

test('휴대폰에서 영문도 넣을 수 있게 종목코드 칸에 숫자판을 띄우지 않는다', async () => {
  await readStock({}, '06827')

  expect(screen.getByLabelText('종목코드').getAttribute('inputmode')).not.toBe('numeric')
})

test('받은 자료에는 종목코드가 함께 보이고, 종목코드를 고치면 앞의 자료가 사라진다', async () => {
  await readStock(stockRoutes(PRICE_DATA))
  expect(await screen.findByText('100,000원')).toBeTruthy()
  expect(screen.getByText('068270 현재가')).toBeTruthy()

  await userEvent.setup().type(screen.getByLabelText('종목코드'), '{Backspace}')

  expect(screen.queryByText('100,000원')).toBeNull()
})

// 지표 표에서 그 이름의 줄의 값 칸.
function indicatorCell(label: string): HTMLElement {
  const row: HTMLElement = within(screen.getByRole('table', { name: '지표' })).getByText(label).closest('tr') as HTMLElement
  return within(row).getAllByRole('cell')[1]
}

function candleOn(day: string, close: number): StockData['daily'][number] {
  return { day, open: close - 200, high: close + 1000, low: close - 1000, close, volume: 12345 }
}

test('최근 5거래일 일봉이 최신부터 보이고, 지표와 계산할 수 없는 지표가 보인다', async () => {
  const days: string[] = ['2026-12-03', '2026-12-04', '2026-12-07', '2026-12-08', '2026-12-09', '2026-12-10']
  const indicators: StockData['indicators'] = { ...NO_INDICATORS, ma5: 101234.5, rsi14: 62.82, avg_trading_value_20: 1250000000 }
  const data: StockData = {
    ...PRICE_DATA,
    daily: days.map((day: string, i: number) => candleOn(day, 100000 + i * 1000)),
    indicators,
    missing: [{ item: 'ma120', reason: 'too_few_candles' }],
  }
  await readStock(stockRoutes(data))

  const daily: HTMLElement = await screen.findByRole('table', { name: '최근 5거래일 일봉' })
  const rows: HTMLElement[] = within(daily).getAllByRole('row').slice(1)
  expect(rows.map((row: HTMLElement) => within(row).getAllByRole('cell')[0].textContent)).toEqual(['2026-12-10', '2026-12-09', '2026-12-08', '2026-12-07', '2026-12-04'])
  expect(within(rows[0]).getByText('105,000')).toBeTruthy()

  for (const [label, value] of [['이동평균 5일', '101,234.5'], ['RSI 14', '62.82'], ['20일 평균 거래대금', '1,250,000,000원'], ['이동평균 120일', '계산할 수 없음']]) {
    expect(indicatorCell(label).textContent).toBe(value)
  }
  expect(screen.getByText('이동평균 120일: 일봉 6개로는 계산할 수 없음')).toBeTruthy()
})

test('일봉을 받지 못하면 일봉 표 없이 이유가 보이고 지표는 "계산할 수 없음"이다', async () => {
  const data: StockData = { ...PRICE_DATA, missing: [{ item: 'daily', reason: 'unreachable' }] }
  await readStock(stockRoutes(data))

  expect(await screen.findByText('일봉: 토스증권에 연결하지 못했습니다')).toBeTruthy()
  expect(screen.queryByRole('table', { name: '최근 5거래일 일봉' })).toBeNull()
  expect(indicatorCell('RSI 14').textContent).toBe('계산할 수 없음')
})

test('위쪽 수치 칸에 현재가와 RSI·ATR·평균 거래대금이 보이고, 현재가가 없으면 현재가 칸만 빠진다', async () => {
  const indicators: StockData['indicators'] = { ...NO_INDICATORS, rsi14: 62.82, avg_trading_value_20: 1250000000 }
  await readStock(stockRoutes({ ...PRICE_DATA, price: null, indicators }))

  expect(await screen.findByText('62.82', { selector: '.stat .v' })).toBeTruthy()
  expect(screen.getByText('1,250,000,000원', { selector: '.stat .v' })).toBeTruthy()
  expect(screen.getByText('계산할 수 없음', { selector: '.stat .v' })).toBeTruthy()
  expect(screen.queryByText('068270 현재가')).toBeNull()
})

type QuarterFinancials = StockData['financials'][number]
const EOK: number = 100_000_000

function won(standalone: number | null, cumulative: number | null): QuarterFinancials['revenue'] {
  return { standalone: standalone === null ? null : standalone * EOK, cumulative: cumulative === null ? null : cumulative * EOK }
}

function quarterOf(quarter: string, period: QuarterFinancials['period'], revenue: number): QuarterFinancials {
  return {
    quarter, period, revenue: won(revenue, revenue * 3), operating_income: won(5252, 12989), net_income: won(783, 7995),
    receivables: won(null, null), receivables_include_others: false, operating_cash_flow: won(-2170, 8684), operating_margin: { standalone: 33.34, cumulative: 31.57 },
  }
}

const FINANCE_DATA: StockData = {
  ...PRICE_DATA,
  financials: [quarterOf('2026Q3', 'latest', 15755), quarterOf('2026Q2', 'previous', 13936), quarterOf('2025Q3', 'year_ago', 10289)],
  disclosures: [
    { date: '2026-11-16', title: '분기보고서 (2026.09)', kind: '정기공시', largest_holder_change: false },
    { date: '2026-10-27', title: '주식등의대량보유상황보고서(일반)', kind: '지분공시', largest_holder_change: true },
  ],
  missing: [{ item: 'financials.2026Q3.receivables', reason: 'not_in_report' }],
}

// 표에서 그 이름의 줄의 칸 글자들.
function rowTexts(table: string, label: string): string[] {
  const row: HTMLElement = within(screen.getByRole('table', { name: table })).getByText(label).closest('tr') as HTMLElement
  return within(row).getAllByRole('cell').map((cell: HTMLElement) => cell.textContent ?? '')
}

test('세 분기의 재무가 분기 단독과 누적 표로 억 원 단위로 보이고, 없는 값은 이유와 함께 비어 있다', async () => {
  await readStock(stockRoutes(FINANCE_DATA))

  const standalone: HTMLElement = await screen.findByRole('table', { name: '재무 (분기 단독)' })
  expect(within(standalone).getAllByRole('columnheader').map((h: HTMLElement) => h.textContent)).toEqual(['항목', '2026년 3분기', '2026년 2분기', '2025년 3분기'])
  expect(rowTexts('재무 (분기 단독)', '매출액')).toEqual(['매출액', '15,755억', '13,936억', '10,289억'])
  expect(rowTexts('재무 (분기 단독)', '영업이익률')).toEqual(['영업이익률', '33.34%', '33.34%', '33.34%'])
  expect(rowTexts('재무 (분기 단독)', '영업활동 현금흐름')[1]).toBe('-2,170억')
  expect(rowTexts('재무 (분기 단독)', '매출채권')[1]).toBe('없음')
  expect(rowTexts('재무 (연초부터 누적)', '매출액')[1]).toBe('47,265억')
  expect(screen.getByText('2026년 3분기 매출채권: 보고서에 없습니다')).toBeTruthy()
})

// 세 분기의 매출채권을 (억 원, 기타채권 포함 여부)로 정한 자료.
function withReceivables(balances: [number | null, boolean][]): StockData {
  const financials: QuarterFinancials[] = FINANCE_DATA.financials.map((q: QuarterFinancials, i: number): QuarterFinancials => ({
    ...q, receivables: won(balances[i][0], balances[i][0]), receivables_include_others: balances[i][1],
  }))
  return { ...FINANCE_DATA, financials, missing: [] }
}

test('기타채권이 섞인 매출채권은 "매출채권(기타채권 포함)"으로 보인다', async () => {
  await readStock(stockRoutes(withReceivables([[150, true], [140, true], [120, true]])))

  await screen.findByRole('table', { name: '재무 (분기 단독)' })
  expect(rowTexts('재무 (분기 단독)', '매출채권(기타채권 포함)')).toEqual(['매출채권(기타채권 포함)', '150억', '140억', '120억'])
  expect(rowTexts('재무 (연초부터 누적)', '매출채권(기타채권 포함)')[1]).toBe('150억')
  expect(screen.queryByText('매출채권')).toBeNull()
})

test('분기마다 매출채권의 뜻이 다르면 두 줄로 나눠 보이고, 다른 줄에 금액이 있는 칸은 "-"다', async () => {
  await readStock(stockRoutes(withReceivables([[150, true], [null, false], [90, false]])))

  await screen.findByRole('table', { name: '재무 (분기 단독)' })
  expect(rowTexts('재무 (분기 단독)', '매출채권')).toEqual(['매출채권', '-', '없음', '90억'])
  expect(rowTexts('재무 (분기 단독)', '매출채권(기타채권 포함)')).toEqual(['매출채권(기타채권 포함)', '150억', '없음', '-'])
})

test('최근 공시가 보이고 최대주주 지분 변동 공시가 표시된다', async () => {
  await readStock(stockRoutes(FINANCE_DATA))

  await screen.findByRole('table', { name: '최근 90일 공시' })
  expect(rowTexts('최근 90일 공시', '분기보고서 (2026.09)')).toEqual(['2026-11-16', '분기보고서 (2026.09)', '정기공시', ''])
  expect(rowTexts('최근 90일 공시', '주식등의대량보유상황보고서(일반)')[3]).toBe('최대주주 지분 변동')
})

test('DART 키가 없으면 재무와 공시 표 없이 "DART 키가 없습니다"가 보인다', async () => {
  const missing: StockData['missing'] = [{ item: 'financials', reason: 'no_dart_key' }, { item: 'disclosures', reason: 'no_dart_key' }]
  await readStock(stockRoutes({ ...PRICE_DATA, missing }))

  expect(await screen.findByText('재무: DART 키가 없습니다')).toBeTruthy()
  expect(screen.getByText('공시: DART 키가 없습니다')).toBeTruthy()
  expect(screen.queryByRole('table', { name: '재무 (분기 단독)' })).toBeNull()
  expect(screen.queryByRole('table', { name: '최근 90일 공시' })).toBeNull()
})

test('보고서가 없는 분기와 앞 분기가 없어 구하지 못한 단독값의 이유가 보인다', async () => {
  const missing: StockData['missing'] = [
    { item: 'financials.2025Q3', reason: 'no_report' },
    { item: 'financials.2026Q2.operating_cash_flow', reason: 'no_previous_report' },
  ]
  await readStock(stockRoutes({ ...PRICE_DATA, missing }))

  expect(await screen.findByText('2025년 3분기 재무: 보고서가 아직 없습니다')).toBeTruthy()
  expect(screen.getByText('2026년 2분기 영업활동 현금흐름: 앞 분기 보고서가 없어 분기 단독값을 구할 수 없습니다')).toBeTruthy()
})

test('1억 원보다 작은 금액은 만 원 단위로 보이고 -0 이 보이지 않는다', async () => {
  const small: QuarterFinancials = { ...quarterOf('2026Q3', 'latest', 1), receivables: { standalone: 30_000_000, cumulative: 30_000_000 }, net_income: { standalone: -4_000, cumulative: 0 } }
  await readStock(stockRoutes({ ...PRICE_DATA, financials: [small] }))

  await screen.findByRole('table', { name: '재무 (분기 단독)' })
  expect(rowTexts('재무 (분기 단독)', '매출채권')[1]).toBe('3,000만')
  expect(rowTexts('재무 (분기 단독)', '당기순이익')[1]).toBe('0만')
  expect(rowTexts('재무 (분기 단독)', '매출액')[1]).toBe('1억')
})

type DailyFlow = StockData['flows'][number]

// 오래된 날부터 6거래일. 마지막 날(12-11)이 가장 최근이다.
const FLOWS: DailyFlow[] = [
  { date: '2026-12-04', foreign_net: 1, institution_net: 1 },
  { date: '2026-12-05', foreign_net: 12000, institution_net: -300 },
  { date: '2026-12-08', foreign_net: -5000, institution_net: 0 },
  { date: '2026-12-09', foreign_net: 3, institution_net: 4 },
  { date: '2026-12-10', foreign_net: 5, institution_net: 6 },
  { date: '2026-12-11', foreign_net: 44749, institution_net: -6159 },
]

test('최근 5거래일의 외국인·기관 순매수가 최근 날부터 주 단위로 보인다', async () => {
  await readStock(stockRoutes({ ...PRICE_DATA, flows: FLOWS }))

  const table: HTMLElement = await screen.findByRole('table', { name: '최근 5거래일 수급' })
  expect(within(table).getAllByRole('columnheader').map((h: HTMLElement) => h.textContent)).toEqual(['날짜', '외국인 (주)', '기관 (주)'])
  const dates: string[] = within(table).getAllByRole('row').slice(1).map((row: HTMLElement): string => within(row).getAllByRole('cell')[0].textContent ?? '')
  expect(dates).toEqual(['2026-12-11', '2026-12-10', '2026-12-09', '2026-12-08', '2026-12-05'])
  expect(rowTexts('최근 5거래일 수급', '2026-12-11')).toEqual(['2026-12-11', '+44,749', '-6,159'])
  expect(rowTexts('최근 5거래일 수급', '2026-12-08')).toEqual(['2026-12-08', '-5,000', '0'])
  expect(within(table).queryByText('2026-12-04')).toBeNull()
})

test('수급을 받지 못하면 표 없이 이유가 보인다', async () => {
  const missing: StockData['missing'] = [{ item: 'flows', reason: 'naver_changed' }]
  await readStock(stockRoutes({ ...PRICE_DATA, missing }))

  expect(await screen.findByText('수급: 네이버 증권의 응답 모양이 바뀌었습니다')).toBeTruthy()
  expect(screen.queryByRole('table', { name: '최근 5거래일 수급' })).toBeNull()
})

test('제목에 종목 이름과 종목코드가 보인다', async () => {
  await readStock(stockRoutes(PRICE_DATA))

  expect(await screen.findByRole('heading', { name: '셀트리온 068270' })).toBeTruthy()
})

test('종목 이름을 받지 못하면 제목에 종목코드만 있고 이유가 보인다', async () => {
  await readStock(stockRoutes({ ...PRICE_DATA, name: null, missing: [{ item: 'name', reason: 'unreachable' }] }))

  expect(await screen.findByText('종목 이름: 토스증권에 연결하지 못했습니다')).toBeTruthy()
  expect(screen.getByRole('heading', { name: '068270' })).toBeTruthy()
})

const DART_URL: string = '/api/stocks/068270/dart'

// DART 칸만 release 를 부를 때까지 붙잡아 두는 fetch. 나머지는 routes 대로 바로 답한다.
function serveHoldingDart(routes: Routes): () => void {
  let release: () => void = () => {}
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit): Promise<Response> => {
    const answer: Answer = answerFor(routes, `${init?.method ?? 'GET'} ${url}`)
    const reply = (): Response => new Response(JSON.stringify(answer.body), { status: answer.status })
    if (url !== DART_URL) return reply()
    return new Promise<Response>((resolve: (response: Response) => void): void => { release = (): void => resolve(reply()) })
  }))
  return () => release()
}

async function readStockHoldingDart(): Promise<{ release: () => void; user: UserEvent }> {
  const release: () => void = serveHoldingDart({ 'GET /api/auth/me': { status: 200, body: jiho }, ...stockRoutes(FINANCE_DATA) })
  render(<App />)
  const user: UserEvent = userEvent.setup()
  await user.type(await screen.findByLabelText('종목코드'), '068270')
  await user.click(screen.getByRole('button', { name: '자료 보기' }))
  return { release, user }
}

test('받은 칸부터 그리고, 기다리는 동안 진행 막대와 기다리는 칸의 자리가 보인다', async () => {
  const { release } = await readStockHoldingDart()

  expect(await screen.findByText('100,000원')).toBeTruthy()
  const bar: HTMLElement = await screen.findByRole('progressbar', { name: '종목 자료 받는 중' })
  await vi.waitFor(() => expect(bar.getAttribute('aria-valuenow')).toBe('4'))
  expect(bar.getAttribute('aria-valuemax')).toBe('5')
  expect(screen.getByText('재무·공시 받는 중')).toBeTruthy()
  expect(screen.queryByRole('table', { name: '최근 90일 공시' })).toBeNull()

  release()

  expect(await screen.findByRole('table', { name: '최근 90일 공시' })).toBeTruthy()
  expect(screen.queryByRole('progressbar')).toBeNull()
  expect(screen.queryByText('재무·공시 받는 중')).toBeNull()
})

test('기다리는 동안 다른 종목을 다시 누르면 늦게 온 앞 종목의 자료를 그리지 않는다', async () => {
  const other: Routes = Object.fromEntries(Object.entries(stockRoutes({ ...PRICE_DATA, name: '다른종목' })).map(([key, answer]: [string, Answer]) => [key.replace('068270', '068271'), answer]))
  const release: () => void = serveHoldingDart({ 'GET /api/auth/me': { status: 200, body: jiho }, ...stockRoutes(FINANCE_DATA), ...other })
  render(<App />)
  const user: UserEvent = userEvent.setup()
  await user.type(await screen.findByLabelText('종목코드'), '068270')
  await user.click(screen.getByRole('button', { name: '자료 보기' }))
  expect(await screen.findByText('100,000원')).toBeTruthy()

  await user.type(screen.getByLabelText('종목코드'), '{Backspace}1')
  await user.click(screen.getByRole('button', { name: '자료 보기' }))
  expect(await screen.findByRole('heading', { name: '다른종목 068271' })).toBeTruthy()
  await vi.waitFor(() => expect(screen.queryByRole('progressbar')).toBeNull())
  release()

  await new Promise((resolve) => setTimeout(resolve, 50))
  expect(screen.queryByRole('table', { name: '최근 90일 공시' })).toBeNull()
})
