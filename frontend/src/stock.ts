// 전략 화면의 "종목 자료" 칸: 종목코드 하나로 모은 자료. 칸마다 따로 받아 받는 대로 그린다.
// 토스 칸(이름, 현재가, 일봉)은 로그인할 때 풀어 둔 토스 키로 받는다.
import type { components } from './api-types.gen'
import { send, type Result } from './api'
import { FINANCE_LABELS, quarterName } from './financeView'
import { REASON_MESSAGES, type Reason } from './reasons'

type Schemas = components['schemas']
// 칸 이름 → 그 칸의 응답. 화면은 이 차례(위에서 아래)로 그린다.
export type PartBodies = {
  name: Schemas['StockName']
  price: Schemas['StockPriceData']
  daily: Schemas['StockDailyData']
  flows: Schemas['StockFlowData']
  dart: Schemas['StockDartData']
}
export type PartName = keyof PartBodies
export const PART_NAMES: PartName[] = ['name', 'price', 'daily', 'flows', 'dart']
// 받은 칸. 없는 칸은 아직 기다리는 중이고, null 은 거절된 칸이다.
export type StockParts = { [K in PartName]?: PartBodies[K] | null }
export type MissingItem = components['schemas']['MissingItem']
export type DailyCandle = components['schemas']['DailyCandle']
export type DailyFlow = components['schemas']['DailyFlow']
export type Indicators = components['schemas']['Indicators']
export type IndicatorRow = { key: keyof Indicators; label: string; format: (value: number) => string }

export const STOCK_CODE_REFUSAL: string = '종목코드는 숫자와 영문 6자리입니다'
const STOCK_REFUSALS: Record<Reason | 'invalid_request', string> = {
  ...REASON_MESSAGES,
  invalid_request: STOCK_CODE_REFUSAL,
}
const INDICATOR_LABELS: Record<keyof Indicators, string> = {
  ma5: '이동평균 5일', ma20: '이동평균 20일', ma60: '이동평균 60일', ma120: '이동평균 120일',
  rsi14: 'RSI 14', atr14: 'ATR 14', avg_trading_value_20: '20일 평균 거래대금',
}
const ITEM_NAMES: Record<string, string> = { name: '종목 이름', price: '현재가', daily: '일봉', financials: '재무', disclosures: '공시', flows: '수급', ...INDICATOR_LABELS, ...FINANCE_LABELS }
// 받지 못한 항목 옆에 붙는 문구라 IP 거절은 짧게 쓴다.
export const MISSING_REASONS: Record<Reason, string> = {
  ...REASON_MESSAGES,
  ip_not_allowed: '토스증권이 이 PC 의 IP 를 허용하지 않습니다',
}

// 종목코드가 아니면 null. 모양을 먼저 본다: 대문자로 먼저 바꾸면 "ß" 가 "SS" 로 늘어나 5글자도 통과한다.
export function toStockCode(text: string): string | null {
  return /^[0-9A-Za-z]{6}$/.test(text) ? text.toUpperCase() : null
}

function formatNumber(value: number): string {
  return value.toLocaleString('ko-KR', { maximumFractionDigits: 2 })
}

function formatWon(value: number): string {
  return `${formatNumber(value)}원`
}

// 지표 표의 줄. 평균 거래대금만 "원"을 붙이고, 나머지는 소수 둘째 자리까지의 수다.
export const INDICATOR_ROWS: IndicatorRow[] = (Object.keys(INDICATOR_LABELS) as (keyof Indicators)[]).map((key: keyof Indicators) => ({
  key,
  label: INDICATOR_LABELS[key],
  format: key === 'avg_trading_value_20' ? formatWon : formatNumber,
}))

export { formatNumber }

function missingReason(missing: MissingItem, dailyCount: number): string {
  if (missing.reason === 'too_few_candles') return `일봉 ${dailyCount}개로는 계산할 수 없음`
  return MISSING_REASONS[missing.reason] ?? missing.reason
}

// 항목 이름. 재무는 "financials.2026Q3"(한 분기), "financials.2026Q3.revenue"(한 값)로도 온다.
function itemName(item: string): string {
  const [head, quarter, field] = item.split('.')
  if (head !== 'financials' || quarter === undefined) return ITEM_NAMES[item] ?? item
  return `${quarterName(quarter)} ${field === undefined ? '재무' : ITEM_NAMES[field] ?? field}`
}

// "현재가: 토스증권에 연결하지 못했습니다" 처럼 받지 못한 항목과 이유를 한 줄로.
export function describeMissing(missing: MissingItem, dailyCount: number): string {
  return `${itemName(missing.item)}: ${missingReason(missing, dailyCount)}`
}

export function readStockPart<K extends PartName>(stockCode: string, part: K): Promise<Result<PartBodies[K]>> {
  return send<PartBodies[K]>('GET', `/api/stocks/${stockCode}/${part}`, null, STOCK_REFUSALS)
}
