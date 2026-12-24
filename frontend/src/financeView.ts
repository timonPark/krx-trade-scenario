// "종목 자료"의 DART 칸: 세 분기 재무 표(분기 단독, 연초부터 누적)와 최근 90일 공시 표.
// 금액은 억 원(1억 미만은 만 원)으로 줄여 보이고, 없는 값은 "없음"이다 (이유는 "받지 못한 자료"에 있다).
import type { components } from './api-types.gen'

type StockDartData = components['schemas']['StockDartData']
type QuarterFinancials = components['schemas']['QuarterFinancials']
type Disclosure = components['schemas']['Disclosure']
type Basis = 'standalone' | 'cumulative'
type WonField = Exclude<keyof QuarterFinancials, 'quarter' | 'period' | 'operating_margin' | 'receivables_include_others'>

export type FinanceView = {
  columns: string[]
  standaloneRows: string[][]
  cumulativeRows: string[][]
  disclosureRows: string[][]
}

const EOK: number = 100_000_000
const EMPTY: string = '없음'
export const FINANCE_LABELS: Record<WonField, string> = {
  revenue: '매출액', operating_income: '영업이익', net_income: '당기순이익',
  receivables: '매출채권', operating_cash_flow: '영업활동 현금흐름',
}
// 회사가 매출채권을 미수금 같은 기타채권과 합쳐 낼 때의 이름.
const RECEIVABLES_WITH_OTHERS: string = '매출채권(기타채권 포함)'
// 금액이 다른 이름의 줄에 있는 칸.
const IN_OTHER_ROW: string = '-'
export const DISCLOSURE_COLUMNS: string[] = ['날짜', '제목', '종류', '표시']

// "2026Q3" → "2026년 3분기"
export function quarterName(quarter: string): string {
  const [year, number] = quarter.split('Q')
  return `${year}년 ${number}분기`
}

const MAN: number = 10_000

// -0 이 "-0" 으로 보이지 않게 0 을 더한다.
function rounded(value: number, unit: number): string {
  return (Math.round(value / unit) + 0).toLocaleString('ko-KR')
}

// 1억 원 이상은 억, 그보다 작으면 만 원 단위 (0억으로 보여 0 과 헷갈리지 않게).
function eok(value: number | null): string {
  if (value === null) return EMPTY
  return Math.abs(value) >= EOK ? `${rounded(value, EOK)}억` : `${rounded(value, MAN)}만`
}

function percent(value: number | null): string {
  return value === null ? EMPTY : `${value.toFixed(2)}%`
}

function wonRow(quarters: QuarterFinancials[], basis: Basis, field: WonField): string[] {
  return [FINANCE_LABELS[field], ...quarters.map((q: QuarterFinancials): string => eok(q[field][basis]))]
}

function receivablesLabel(quarter: QuarterFinancials): string {
  return quarter.receivables_include_others ? RECEIVABLES_WITH_OTHERS : FINANCE_LABELS.receivables
}

function receivablesCell(quarter: QuarterFinancials, basis: Basis, label: string): string {
  const amount: number | null = quarter.receivables[basis]
  return amount !== null && receivablesLabel(quarter) !== label ? IN_OTHER_ROW : eok(amount)
}

// 매출채권 줄. 분기마다 뜻이 다르면(기타채권이 섞인 분기와 아닌 분기) 이름마다 한 줄씩 나눈다.
function receivablesRows(quarters: QuarterFinancials[], basis: Basis): readonly string[][] {
  const found: readonly string[] = quarters.filter((q: QuarterFinancials): boolean => q.receivables[basis] !== null).map(receivablesLabel)
  const labels: readonly string[] = [FINANCE_LABELS.receivables, RECEIVABLES_WITH_OTHERS].filter((label: string): boolean => found.includes(label))
  return (labels.length > 0 ? labels : [FINANCE_LABELS.receivables])
    .map((label: string): string[] => [label, ...quarters.map((q: QuarterFinancials): string => receivablesCell(q, basis, label))])
}

// 영업이익 다음 줄에 영업이익률을 둔다.
function financeRows(quarters: QuarterFinancials[], basis: Basis): string[][] {
  const margin: string[] = ['영업이익률', ...quarters.map((q: QuarterFinancials): string => percent(q.operating_margin[basis]))]
  const [revenue, income, net, cash] = (['revenue', 'operating_income', 'net_income', 'operating_cash_flow'] as WonField[])
    .map((field: WonField): string[] => wonRow(quarters, basis, field))
  return [revenue, income, margin, net, ...receivablesRows(quarters, basis), cash]
}

function disclosureRow(item: Disclosure): string[] {
  return [item.date, item.title, item.kind, item.largest_holder_change ? '최대주주 지분 변동' : '']
}

export function toFinanceView(data: StockDartData): FinanceView {
  return {
    columns: ['항목', ...data.financials.map((q: QuarterFinancials) => quarterName(q.quarter))],
    standaloneRows: financeRows(data.financials, 'standalone'),
    cumulativeRows: financeRows(data.financials, 'cumulative'),
    disclosureRows: data.disclosures.map(disclosureRow),
  }
}
