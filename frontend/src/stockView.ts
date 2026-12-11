// "종목 자료"의 결과를 디자인 시스템 컴포넌트로 그리기 위한 값. 숫자 서식과 문구는 여기서 만든다.
// 위쪽 수치 칸(현재가, RSI, ATR, 평균 거래대금)은 시안의 .stat 모양이다.
import { formatCheckedAt } from './ip'
import type { StatItem } from './design'
import { describeMissing, formatNumber, INDICATOR_ROWS, type DailyCandle, type IndicatorRow, type MissingItem, type StockData } from './stock'

export type StockView = {
  stats: StatItem[]
  dailyRows: string[][]
  indicatorRows: string[][]
  missingLines: string[]
}
const NOT_COMPUTED: string = '계산할 수 없음'
// 위쪽 수치 칸에 현재가와 함께 보이는 지표.
const HEADLINE_INDICATORS: (keyof StockData['indicators'])[] = ['rsi14', 'atr14', 'avg_trading_value_20']

function priceStat(data: StockData): StatItem[] {
  if (data.price === null) return []
  const value: string = `${data.price.price.toLocaleString('ko-KR')}원`
  return [{ label: `${data.stock_code} 현재가`, value, captionLabel: '받은 시각', caption: formatCheckedAt(data.price.at) }]
}

function indicatorText(data: StockData, row: IndicatorRow): string {
  const value: number | null = data.indicators[row.key] ?? null
  return value === null ? NOT_COMPUTED : row.format(value)
}

function headlineStats(data: StockData): StatItem[] {
  const rows: IndicatorRow[] = INDICATOR_ROWS.filter((row: IndicatorRow): boolean => HEADLINE_INDICATORS.includes(row.key))
  return rows.map((row: IndicatorRow): StatItem => ({ label: row.label, value: indicatorText(data, row) }))
}

// 최근 5거래일, 최신부터.
function dailyRows(data: StockData): string[][] {
  const recent: DailyCandle[] = data.daily.slice(-5).reverse()
  return recent.map((c: DailyCandle): string[] => [c.day, ...[c.open, c.high, c.low, c.close, c.volume].map(formatNumber)])
}

function indicatorRows(data: StockData): string[][] {
  return INDICATOR_ROWS.map((row: IndicatorRow): string[] => [row.label, indicatorText(data, row)])
}

export function toStockView(data: StockData): StockView {
  return {
    stats: [...priceStat(data), ...headlineStats(data)],
    dailyRows: dailyRows(data),
    indicatorRows: indicatorRows(data),
    missingLines: data.missing.map((item: MissingItem): string => describeMissing(item, data.daily.length)),
  }
}
