// @vitest-environment jsdom
// 새 전략 요청 칸: 요청 전 안내, 작성 불가와 사유, 판정중(다음 단계 대기). 사용자가 보는 글자로 확인한다.
import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent, { type UserEvent } from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import StrategyRequestCard from '../src/StrategyRequestCard'
import type { components } from '../src/api-types.gen'

type StrategyRequest = components['schemas']['StrategyRequest']
type JudgedLine = components['schemas']['JudgedLine']
type Answer = { status: number; body: unknown }

const READY: Answer = { status: 200, body: { ready: true } }
const FOUND: JudgedLine = { item: 'stock_code', result: 'passed', value: '토스증권에 있는 종목', missing_reason: null }
const TOO_FEW: JudgedLine = { item: 'daily_count', result: 'failed', value: '87거래일 (120거래일 이상이어야 함)', missing_reason: null }
const NOT_CHECKED: JudgedLine = { item: 'daily_count', result: 'not_checked', value: null, missing_reason: null }
const REJECTED: StrategyRequest = {
  id: 7, stock_code: '068270', stock_name: '셀트리온', stock_themes: ['바이오시밀러', '밸류업'], status: 'rejected', stage: null, reason: 'few_trading_days',
  requested_at: '2026-12-11T01:15:00Z', decided_at: '2026-12-11T01:15:02Z', lines: [FOUND, TOO_FEW],
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function serve(ready: Answer, asked?: Answer): void {
  vi.stubGlobal('fetch', vi.fn(async (url: string): Promise<Response> => {
    const answer: Answer | undefined = url.endsWith('/ready') ? ready : asked
    if (answer === undefined) throw new Error(`응답표에 없는 요청: ${url}`)
    return new Response(JSON.stringify(answer.body), { status: answer.status })
  }))
}

async function ask(asked: Answer, stockCode: string = '068270'): Promise<UserEvent> {
  serve(READY, asked)
  render(<StrategyRequestCard />)
  const user: UserEvent = userEvent.setup()
  await user.type(screen.getByLabelText('전략을 쓸 종목코드'), stockCode)
  await user.click(screen.getByRole('button', { name: '전략 작성 요청' }))
  return user
}

function rowTexts(): string[][] {
  const rows: HTMLElement[] = within(screen.getByRole('table', { name: '작성 가능 판정' })).getAllByRole('row').slice(1)
  return rows.map((row: HTMLElement): string[] => within(row).getAllByRole('cell').map((cell: HTMLElement): string => cell.textContent ?? ''))
}

test.each([
  ['no_toss_key', '전략을 요청하려면 "연결 설정"에서 토스 키를 먼저 넣어 주세요'],
  ['toss_key_locked', '토스 키를 쓰려면 다시 로그인해 주세요'],
])('%s 인 계정은 요청하기 전에 안내가 보인다', async (reason: string, message: string) => {
  serve({ status: 409, body: { reason } })
  render(<StrategyRequestCard />)

  expect((await screen.findByRole('alert')).textContent).toBe(message)
})

test('일봉이 모자라면 작성 불가와 사유가 표보다 먼저 보인다', async () => {
  await ask({ status: 201, body: REJECTED })

  expect(await screen.findByText('작성 불가')).toBeTruthy()
  const conclusion: HTMLElement = screen.getByText('이 종목은 지금 전략을 쓸 수 없습니다')
  expect(screen.getByText('거래한 날이 모자랍니다')).toBeTruthy()
  expect(screen.getByText('일봉 수: 87거래일 (120거래일 이상이어야 함)')).toBeTruthy()
  expect(conclusion.compareDocumentPosition(screen.getByRole('table')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  expect(rowTexts()).toEqual([
    ['종목코드', '통과', '토스증권에 있는 종목'],
    ['일봉 수', '탈락', '87거래일 (120거래일 이상이어야 함)'],
  ])
  expect(screen.getByText('요청 2026-12-11 10:15 · 판정 2026-12-11 10:15')).toBeTruthy()
})

test('자료를 받지 못하면 자료 없음과 이유가 보이고, 보지 않은 단계도 이유가 보인다', async () => {
  const missing: JudgedLine = { item: 'stock_code', result: 'missing', value: null, missing_reason: 'unreachable' }
  await ask({ status: 201, body: { ...REJECTED, reason: 'no_data', lines: [missing, NOT_CHECKED] } })

  expect(await screen.findByText('판정에 필요한 자료를 받지 못했습니다 (자료 없음)')).toBeTruthy()
  expect(rowTexts()).toEqual([
    ['종목코드', '자료 없음', '토스증권에 연결하지 못했습니다'],
    ['일봉 수', '보지 않음', '앞 단계에서 멈춰 보지 않았습니다'],
  ])
})

test('없는 종목이면 같은 말을 되풀이하지 않고 사유가 한 줄로 보인다', async () => {
  const unknown: JudgedLine = { item: 'stock_code', result: 'failed', value: '토스증권에 없는 종목', missing_reason: null }
  await ask({ status: 201, body: { ...REJECTED, reason: 'stock_not_found', lines: [unknown, NOT_CHECKED] } })

  expect((await screen.findAllByRole('listitem')).map((item: HTMLElement) => item.textContent)).toEqual(['토스증권에 없는 종목입니다. 종목코드를 확인해 주세요'])
})

test('무슨 종목인지 이름과 종목코드가 함께 보인다', async () => {
  await ask({ status: 201, body: REJECTED })

  expect((await screen.findByRole('heading', { level: 3, name: '셀트리온 068270' }))).toBeTruthy()
})

test.each([
  ['테마가 있으면 이름을 보인다', ['바이오시밀러', '밸류업'], '테마: 바이오시밀러 · 밸류업'],
  ['테마가 많으면 다섯 개와 나머지 수를 보인다', ['가', '나', '다', '라', '마', '바', '사'], '테마: 가 · 나 · 다 · 라 · 마 외 2개'],
  ['어느 테마에도 없으면 그렇다고 보인다', [], '테마: 네이버 증권의 테마에 들어 있지 않습니다'],
  ['테마를 받지 못하면 그렇다고 보인다', null, '테마를 받지 못했습니다'],
])('%s', async (_: string, themes: string[] | null, shown: string) => {
  await ask({ status: 201, body: { ...REJECTED, stock_themes: themes } })

  expect(await screen.findByText(shown)).toBeTruthy()
})

test('없는 종목이면 테마 칸을 보이지 않는다', async () => {
  await ask({ status: 201, body: { ...REJECTED, stock_name: null, stock_themes: [], reason: 'stock_not_found' } })

  await screen.findByText('작성 불가')
  expect(screen.queryByText(/^테마/)).toBeNull()
})

test('종목 이름을 받지 못하면 그렇다고 보인다', async () => {
  await ask({ status: 201, body: { ...REJECTED, stock_name: null } })

  expect(await screen.findByText('종목 이름을 받지 못했습니다')).toBeTruthy()
})

test('두 단계를 통과하면 판정중이고 여기서 멈춘다는 안내가 보인다', async () => {
  const enough: JudgedLine = { ...TOO_FEW, result: 'passed', value: '최근 199거래일 확인 (120거래일 이상)' }
  await ask({ status: 201, body: { ...REJECTED, status: 'judging', stage: 'waiting_next', reason: null, decided_at: null, lines: [FOUND, enough] } })

  expect(await screen.findByText('판정중 · 다음 단계 대기')).toBeTruthy()
  expect(screen.getByText('지금 볼 수 있는 항목은 모두 통과했습니다')).toBeTruthy()
  expect(screen.queryByText('작성 불가')).toBeNull()
})

test('종목코드가 숫자와 영문 6자리가 아니면 서버에 보내지 않고 안내한다', async () => {
  await ask({ status: 500, body: {} }, '06827')

  expect((await screen.findByRole('alert')).textContent).toBe('종목코드는 숫자와 영문 6자리입니다')
  expect(vi.mocked(fetch).mock.calls.map((call: Parameters<typeof fetch>): unknown => call[0])).toEqual(['/api/strategy-requests/ready'])
})

test('종목코드를 고치면 앞 요청의 결과가 사라진다', async () => {
  const user: UserEvent = await ask({ status: 201, body: REJECTED })
  await screen.findByText('작성 불가')

  await user.type(screen.getByLabelText('전략을 쓸 종목코드'), '{Backspace}')

  expect(screen.queryByText('작성 불가')).toBeNull()
})

test('요청이 성공하면 화면을 열 때의 안내가 사라진다', async () => {
  serve({ status: 409, body: { reason: 'no_toss_key' } }, { status: 201, body: REJECTED })
  render(<StrategyRequestCard />)
  await screen.findByRole('alert')

  await userEvent.type(screen.getByLabelText('전략을 쓸 종목코드'), '068270')
  await userEvent.click(screen.getByRole('button', { name: '전략 작성 요청' }))

  expect(await screen.findByText('작성 불가')).toBeTruthy()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('요청이 거절되면 그 이유가 보인다', async () => {
  await ask({ status: 409, body: { reason: 'toss_key_locked' } })

  expect((await screen.findByRole('alert')).textContent).toBe('토스 키를 쓰려면 다시 로그인해 주세요')
})

test('판정하는 사이 종목코드를 고치면 늦게 온 앞 요청의 결과를 보이지 않는다', async () => {
  let answer: (response: Response) => void = () => undefined
  const late: Promise<Response> = new Promise((resolve: (response: Response) => void): void => { answer = resolve })
  vi.stubGlobal('fetch', vi.fn(async (url: string): Promise<Response> => url.endsWith('/ready') ? new Response(JSON.stringify(READY.body)) : late))
  render(<StrategyRequestCard />)
  await userEvent.type(screen.getByLabelText('전략을 쓸 종목코드'), '068270')
  await userEvent.click(screen.getByRole('button', { name: '전략 작성 요청' }))
  await userEvent.type(screen.getByLabelText('전략을 쓸 종목코드'), '{Backspace}')

  answer(new Response(JSON.stringify(REJECTED), { status: 201 }))

  await waitFor(() => expect(screen.queryByText('판정하고 있습니다…')).toBeNull())
  expect(screen.queryByText('작성 불가')).toBeNull()
})
