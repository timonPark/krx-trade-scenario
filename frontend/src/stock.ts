// 전략 화면의 "종목 자료" 칸: 종목코드 하나로 모은 자료. 로그인할 때 풀어 둔 토스 키로 받는다.
import type { components } from './api-types.gen'
import { send, type Result } from './api'

export type StockData = components['schemas']['StockData']
export type MissingItem = components['schemas']['MissingItem']

const STOCK_REFUSALS: Record<string, string> = {
  no_toss_key: '토스 키를 먼저 넣어 주세요',
  toss_key_locked: '토스 키를 쓰려면 다시 로그인해 주세요',
  invalid_request: '종목코드는 숫자 6자리입니다',
}
const ITEM_NAMES: Record<string, string> = { price: '현재가' }
const MISSING_REASONS: Record<string, string> = {
  unreachable: '토스증권에 연결하지 못했습니다',
  ip_not_allowed: '토스증권이 이 PC 의 IP 를 허용하지 않습니다',
  invalid_key: '토스 키가 더는 유효하지 않습니다. 키를 다시 넣어 주세요',
  stock_not_found: '토스증권에 없는 종목입니다',
}

export function isStockCode(text: string): boolean {
  return /^[0-9]{6}$/.test(text)
}

// "현재가: 토스증권에 연결하지 못했습니다" 처럼 받지 못한 항목과 이유를 한 줄로.
export function describeMissing(missing: MissingItem): string {
  return `${ITEM_NAMES[missing.item] ?? missing.item}: ${MISSING_REASONS[missing.reason] ?? missing.reason}`
}

export function readStockData(stockCode: string): Promise<Result<StockData>> {
  return send<StockData>('GET', `/api/stocks/${stockCode}/data`, null, STOCK_REFUSALS)
}
