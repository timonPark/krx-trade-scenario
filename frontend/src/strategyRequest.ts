// "새 전략 요청" 칸: 요청하고, 작성 가능 판정의 결과를 화면에 보일 글자로 바꾼다.
// 코드 판정의 결과는 고정 화면이라 디자인 시스템 컴포넌트로 그린다 (TRD 3장 "화면 그리기").
import type { components } from './api-types.gen'
import { send, type Result } from './api'
import type { NoteTone } from './design'
import { formatCheckedAt } from './ip'
import { REASON_MESSAGES, REJECTION_MESSAGES, type MissingReason, type Reason } from './reasons'
import { MISSING_REASONS, STOCK_CODE_REFUSAL } from './stock'

export type StrategyRequest = components['schemas']['StrategyRequest']
type StrategyAsk = components['schemas']['StrategyAsk']
export type Readiness = components['schemas']['Readiness']
type JudgedLine = components['schemas']['JudgedLine']
export type Conclusion = Readonly<{ pill: string; tone: NoteTone; title: string; lines: string[] }>

const REQUEST_REFUSALS: Record<Reason | 'invalid_request', string> = {
  ...REASON_MESSAGES,
  no_toss_key: '전략을 요청하려면 "연결 설정"에서 토스 키를 먼저 넣어 주세요',
  invalid_request: STOCK_CODE_REFUSAL,
}
const ITEM_LABELS: Record<JudgedLine['item'], string> = { stock_code: '종목코드', daily_count: '일봉 수' }
const RESULT_LABELS: Record<JudgedLine['result'], string> = { passed: '통과', failed: '탈락', missing: '자료 없음', not_checked: '보지 않음' }
const STAGE_LABELS: Record<NonNullable<StrategyRequest['stage']>, string> = { ...ITEM_LABELS, waiting_next: '다음 단계 대기' }
export const LINE_COLUMNS: readonly string[] = ['확인 항목', '결과', '값']

// 요청하기 전에 토스 키가 있고 쓸 수 있는지 본다.
export function checkReady(): Promise<Result<Readiness>> {
  return send<Readiness>('GET', '/api/strategy-requests/ready', null, REQUEST_REFUSALS)
}

export function requestStrategy(stockCode: string): Promise<Result<StrategyRequest>> {
  const ask: StrategyAsk = { stock_code: stockCode }
  return send<StrategyRequest>('POST', '/api/strategy-requests', ask, REQUEST_REFUSALS)
}

function missingText(reason: MissingReason | null): string {
  if (reason === null || reason === 'too_few_candles') return '받지 못했습니다'
  return MISSING_REASONS[reason]
}

function valueText(line: JudgedLine): string {
  if (line.result === 'not_checked') return '앞 단계에서 멈춰 보지 않았습니다'
  return line.value ?? missingText(line.missing_reason)
}

export function lineRows(request: StrategyRequest): string[][] {
  return request.lines.map((line: JudgedLine): string[] => [ITEM_LABELS[line.item], RESULT_LABELS[line.result], valueText(line)])
}

// 작성 불가를 부른 줄: "일봉 수: 87거래일 (120거래일 이상이어야 함)". 없는 종목은 사유 문구가 이미 같은 말이라 뺀다.
function stoppedLines(request: StrategyRequest): string[] {
  if (request.reason === 'stock_not_found') return []
  const stopped: JudgedLine[] = request.lines.filter((line: JudgedLine): boolean => line.result === 'failed' || line.result === 'missing')
  return stopped.map((line: JudgedLine): string => `${ITEM_LABELS[line.item]}: ${valueText(line)}`)
}

// 맨 위에 보일 결론과 그 이유.
export function toConclusion(request: StrategyRequest): Conclusion {
  if (request.reason !== null) {
    return { pill: '작성 불가', tone: 'danger', title: '이 종목은 지금 전략을 쓸 수 없습니다', lines: [REJECTION_MESSAGES[request.reason], ...stoppedLines(request)] }
  }
  const pill: string = request.stage === null ? '판정중' : `판정중 · ${STAGE_LABELS[request.stage]}`
  return { pill, tone: 'info', title: '지금 볼 수 있는 항목은 모두 통과했습니다', lines: ['나머지 판정은 아직 준비 중이라 여기서 멈춥니다. 전략은 만들어지지 않았습니다'] }
}

// 없는 종목은 이름도 없으므로, 받지 못한 것과 가른다.
export function nameMissing(request: StrategyRequest): boolean {
  return request.stock_name === null && request.reason !== 'stock_not_found'
}

const SHOWN_THEMES: number = 5
export type ThemeText = Readonly<{ shown: string; rest: string }>

// 테마가 다섯 개를 넘으면 나머지(rest)는 눌러서 편다. 없는 종목이면 보일 것이 없다.
export function themeText(request: StrategyRequest): ThemeText | null {
  if (request.reason === 'stock_not_found') return null
  const themes: string[] | null = request.stock_themes
  if (themes === null) return { shown: '테마를 받지 못했습니다', rest: '' }
  if (themes.length === 0) return { shown: '테마: 네이버 증권의 테마에 들어 있지 않습니다', rest: '' }
  const rest: string[] = themes.slice(SHOWN_THEMES)
  const more: string = rest.length > 0 ? ` 외 ${rest.length}개` : ''
  return { shown: `테마: ${themes.slice(0, SHOWN_THEMES).join(' · ')}${more}`, rest: rest.join(' · ') }
}

export function timeText(request: StrategyRequest): string {
  const asked: string = `요청 ${formatCheckedAt(request.requested_at)}`
  return request.decided_at === null ? asked : `${asked} · 판정 ${formatCheckedAt(request.decided_at)}`
}
