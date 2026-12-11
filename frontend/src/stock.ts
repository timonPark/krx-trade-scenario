// 전략 화면의 "종목 자료" 칸: 종목코드 하나로 모은 자료. 로그인할 때 풀어 둔 토스 키로 받는다.
import type { components } from './api-types.gen'
import { send, type Result } from './api'

export type StockData = components['schemas']['StockData']
export type MissingItem = components['schemas']['MissingItem']
export type DailyCandle = components['schemas']['DailyCandle']
export type Indicators = components['schemas']['Indicators']
export type IndicatorRow = { key: keyof Indicators; label: string; format: (value: number) => string }

const STOCK_REFUSALS: Record<string, string> = {
  no_toss_key: '토스 키를 먼저 넣어 주세요',
  toss_key_locked: '토스 키를 쓰려면 다시 로그인해 주세요',
  invalid_request: '종목코드는 숫자 6자리입니다',
}
const INDICATOR_LABELS: Record<keyof Indicators, string> = {
  ma5: '이동평균 5일', ma20: '이동평균 20일', ma60: '이동평균 60일', ma120: '이동평균 120일',
  rsi14: 'RSI 14', atr14: 'ATR 14', avg_trading_value_20: '20일 평균 거래대금',
}
const ITEM_NAMES: Record<string, string> = { price: '현재가', daily: '일봉', ...INDICATOR_LABELS }
const MISSING_REASONS: Record<string, string> = {
  unreachable: '토스증권에 연결하지 못했습니다',
  ip_not_allowed: '토스증권이 이 PC 의 IP 를 허용하지 않습니다',
  invalid_key: '토스 키가 더는 유효하지 않습니다. 키를 다시 넣어 주세요',
  stock_not_found: '토스증권에 없는 종목입니다',
}

export function isStockCode(text: string): boolean {
  return /^[0-9]{6}$/.test(text)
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

// "현재가: 토스증권에 연결하지 못했습니다" 처럼 받지 못한 항목과 이유를 한 줄로.
export function describeMissing(missing: MissingItem, dailyCount: number): string {
  return `${ITEM_NAMES[missing.item] ?? missing.item}: ${missingReason(missing, dailyCount)}`
}

export function readStockData(stockCode: string): Promise<Result<StockData>> {
  return send<StockData>('GET', `/api/stocks/${stockCode}/data`, null, STOCK_REFUSALS)
}
