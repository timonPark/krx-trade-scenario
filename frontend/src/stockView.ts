// "종목 자료"의 칸을 디자인 시스템 컴포넌트로 그리기 위한 값. 숫자 서식과 문구는 여기서 만든다.
// 위쪽 수치 칸(현재가, RSI, ATR, 평균 거래대금)은 시안의 .stat 모양이다.
import { formatCheckedAt } from './ip'
import type { StatItem } from './design'
import { describeMissing, formatNumber, INDICATOR_ROWS, PART_NAMES, type DailyCandle, type DailyFlow, type IndicatorRow, type MissingItem, type PartBodies, type PartName, type StockParts } from './stock'

type PriceData = PartBodies['price']
type DailyData = PartBodies['daily']
type FlowData = PartBodies['flows']

const NOT_COMPUTED: string = '계산할 수 없음'
// 위쪽 수치 칸에 현재가와 함께 보이는 지표.
const HEADLINE_INDICATORS: (keyof DailyData['indicators'])[] = ['rsi14', 'atr14', 'avg_trading_value_20']

function priceStat(price: PriceData, stockCode: string): StatItem[] {
  if (price.price === null) return []
  const value: string = `${price.price.price.toLocaleString('ko-KR')}원`
  return [{ label: `${stockCode} 현재가`, value, captionLabel: '받은 시각', caption: formatCheckedAt(price.price.at) }]
}

function indicatorText(daily: DailyData, row: IndicatorRow): string {
  const value: number | null = daily.indicators[row.key] ?? null
  return value === null ? NOT_COMPUTED : row.format(value)
}

function headlineStats(daily: DailyData): StatItem[] {
  const rows: IndicatorRow[] = INDICATOR_ROWS.filter((row: IndicatorRow): boolean => HEADLINE_INDICATORS.includes(row.key))
  return rows.map((row: IndicatorRow): StatItem => ({ label: row.label, value: indicatorText(daily, row) }))
}

// 위쪽 수치 칸: 받은 칸의 것만.
export function topStats(parts: StockParts, stockCode: string): StatItem[] {
  return [...(parts.price ? priceStat(parts.price, stockCode) : []), ...(parts.daily ? headlineStats(parts.daily) : [])]
}

// 최근 5거래일, 최신부터.
export function dailyRows(daily: DailyData): string[][] {
  const recent: DailyCandle[] = daily.daily.slice(-5).reverse()
  return recent.map((c: DailyCandle): string[] => [c.day, ...[c.open, c.high, c.low, c.close, c.volume].map(formatNumber)])
}

// 순매수(주). 네이버 화면처럼 매수 우위면 + 를 붙인다.
function signedShares(value: number): string {
  return value > 0 ? `+${formatNumber(value)}` : formatNumber(value)
}

// 최근 5거래일 수급, 최신부터.
export function flowRows(flows: FlowData): string[][] {
  const recent: DailyFlow[] = flows.flows.slice(-5).reverse()
  return recent.map((f: DailyFlow): string[] => [f.date, signedShares(f.foreign_net), signedShares(f.institution_net)])
}

export function indicatorRows(daily: DailyData): string[][] {
  return INDICATOR_ROWS.map((row: IndicatorRow): string[] => [row.label, indicatorText(daily, row)])
}

// 받은 칸들의 받지 못한 항목을 칸 차례대로 한 줄씩.
export function missingLines(parts: StockParts): string[] {
  const dailyCount: number = parts.daily?.daily.length ?? 0
  const items: MissingItem[] = PART_NAMES.flatMap((part: PartName): MissingItem[] => parts[part]?.missing ?? [])
  return items.map((item: MissingItem): string => describeMissing(item, dailyCount))
}

// 답이 온 칸 수 (거절된 칸도 센다).
export function receivedCount(parts: StockParts): number {
  return PART_NAMES.filter((part: PartName): boolean => parts[part] !== undefined).length
}
