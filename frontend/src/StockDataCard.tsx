import { useRef, useState, type ChangeEvent, type ReactElement } from 'react'
import type { Result } from './api'
import NoteView from './NoteView'
import { PART_NAMES, readStockPart, STOCK_CODE_REFUSAL, toStockCode, type PartBodies, type PartName, type StockParts } from './stock'
import { Heading, Notice, Pending, ProgressBar, StatGrid } from './design'
import { dailyRows, flowRows, indicatorRows, missingLines, receivedCount, topStats } from './stockView'
import { DISCLOSURE_COLUMNS, toFinanceView, type FinanceView } from './financeView'
import Table from './Table'
import { useSubmit, type Note, type Submit } from './submit'

// 보이는 자료: 누른 때의 종목코드와 지금까지 받은 칸.
type Shown = { stockCode: string; parts: StockParts }
type StockForm = {
  stockCode: string
  changeStockCode: (value: string) => void
  shown: Shown | null
  note: Note
  sending: boolean
  submit: () => void
}

type ReadPart = <K extends PartName>(id: number, stockCode: string, part: K) => Promise<void>
type SetShown = (update: (now: Shown | null) => Shown | null) => void

const READ_FAILED: string = '서버 응답을 읽지 못했습니다'

// 종목코드를 넣고 "자료 보기"를 누르면 칸마다 받는 대로 위에서부터 그린다. 비밀번호는 묻지 않는다.
export default function StockDataCard(): ReactElement {
  const form: StockForm = useStockForm()
  return (
    <section className="card" aria-labelledby="stock-title">
      <h2 id="stock-title">종목 자료</h2>
      <label htmlFor="stock-code">종목코드</label>
      <div className="row">
        {/* 값을 넣는 도중에 대문자로 바꾸면 가운데를 고칠 때 커서가 끝으로 튄다. 보이는 모양만 바꾸고 값은 누를 때 바꾼다. */}
        <input id="stock-code" className="stock-code" maxLength={6} value={form.stockCode} onChange={(e: ChangeEvent<HTMLInputElement>) => form.changeStockCode(e.target.value.trim())} />
        <button className="btn" disabled={form.sending} onClick={form.submit}>자료 보기</button>
      </div>
      <NoteView note={form.note} />
      {form.shown && <StockDataView shown={form.shown} />}
    </section>
  )
}

// 칸 하나를 받아 넣는다. 그 사이 종목코드를 고쳤거나 다시 눌렀으면 늦게 온 앞 요청의 칸은 버린다.
function usePartReader(request: { current: number }, form: Submit, setShown: SetShown): ReadPart {
  return async function readPart<K extends PartName>(id: number, stockCode: string, part: K): Promise<void> {
    const failed: Result<PartBodies[K]> = { kind: 'refused', message: READ_FAILED }
    const result: Result<PartBodies[K]> = await readStockPart(stockCode, part).catch(() => failed)
    if (request.current !== id) return
    if (result.kind === 'refused') form.refuse(result.message)
    const body: PartBodies[K] | null = result.kind === 'ok' ? result.body : null
    setShown((now: Shown | null): Shown | null => now && { ...now, parts: { ...now.parts, [part]: body } })
  }
}

// 새로 누르거나 종목코드를 고치면 앞의 자료를 지우고, 아직 오지 않은 앞 요청의 칸도 버린다.
// 종목코드가 숫자와 영문 6자리가 아니면 서버에 보내지 않는다. 다섯 칸이 모두 올 때까지 버튼을 막는다.
function useStockForm(): StockForm {
  const [stockCode, setStockCode] = useState<string>('')
  const [shown, setShown] = useState<Shown | null>(null)
  const request: { current: number } = useRef<number>(0)
  const form: Submit = useSubmit()
  const readPart: ReadPart = usePartReader(request, form, setShown)

  function submit(): void {
    const id: number = ++request.current
    const asked: string | null = toStockCode(stockCode)
    if (asked === null) return form.refuse(STOCK_CODE_REFUSAL)
    form.clear()
    startReading(id, asked, readPart, setShown)
  }

  function changeStockCode(value: string): void {
    request.current += 1
    setStockCode(value)
    setShown(null)
  }

  return { stockCode, changeStockCode, shown, note: form.note, sending: isReceiving(shown), submit }
}

// 빈 칸들을 먼저 보이고, 다섯 칸을 한꺼번에 부른다.
function startReading(id: number, stockCode: string, readPart: ReadPart, setShown: SetShown): void {
  setShown((): Shown => ({ stockCode, parts: {} }))
  for (const part of PART_NAMES) void readPart(id, stockCode, part)
}

function isReceiving(shown: Shown | null): boolean {
  return shown !== null && receivedCount(shown.parts) < PART_NAMES.length
}

const DAILY_COLUMNS: string[] = ['날짜', '시가', '고가', '저가', '종가', '거래량']
const FLOW_COLUMNS: string[] = ['날짜', '외국인 (주)', '기관 (주)']

// 받은 칸을 위에서부터: 제목, 수치, 일봉, 수급, 지표, 재무·공시, 받지 못한 자료. 고정 데이터라 디자인 시스템
// 컴포넌트로 바로 그린다 (TRD 3장 "화면 그리기"). 아직 오지 않은 칸은 자리만 잡는다.
function StockDataView({ shown }: { shown: Shown }): ReactElement {
  const { stockCode, parts } = shown
  const received: number = receivedCount(parts)
  const lines: string[] = missingLines(parts)
  return (
    <>
      {received < PART_NAMES.length && <ProgressBar label="종목 자료 받는 중" done={received} total={PART_NAMES.length} />}
      <h3 className="stock-title">{parts.name?.name && `${parts.name.name} `}<span className="sub">{stockCode}</span></h3>
      {parts.price === undefined && <Pending label="현재가 받는 중" />}
      {topStats(parts, stockCode).length > 0 && <StatGrid items={topStats(parts, stockCode)} />}
      <DailySections daily={parts.daily} flows={parts.flows} />
      <DartSections dart={parts.dart} />
      {lines.length > 0 && <Notice tone="danger" title="받지 못한 자료" lines={lines} />}
    </>
  )
}

// 일봉, 수급, 지표. 일봉과 지표는 같은 칸에서 온다.
function DailySections({ daily, flows }: Pick<StockParts, 'daily' | 'flows'>): ReactElement {
  const candles: string[][] = daily ? dailyRows(daily) : []
  const flowLines: string[][] = flows ? flowRows(flows) : []
  return (
    <>
      {daily === undefined && <Pending label="일봉·지표 받는 중" />}
      {candles.length > 0 && <><Heading text="최근 5거래일 일봉" /><Table label="최근 5거래일 일봉" columns={DAILY_COLUMNS} rows={candles} /></>}
      {flows === undefined && <Pending label="수급 받는 중" />}
      {flowLines.length > 0 && <><Heading text="최근 5거래일 수급 (한국거래소)" /><Table label="최근 5거래일 수급" columns={FLOW_COLUMNS} rows={flowLines} /></>}
      {daily && <><Heading text="지표" /><Table label="지표" columns={[]} rows={indicatorRows(daily)} /></>}
    </>
  )
}

// DART 의 재무(세 분기)와 최근 공시. 받은 것이 없으면 표를 그리지 않는다 (이유는 "받지 못한 자료"에).
function DartSections({ dart }: Pick<StockParts, 'dart'>): ReactElement | null {
  if (dart === undefined) return <Pending label="재무·공시 받는 중" />
  if (dart === null) return null
  const view: FinanceView = toFinanceView(dart)
  return (
    <>
      {dart.financials.length > 0 && <>
        <Heading text="재무 (분기 단독)" /><Table label="재무 (분기 단독)" columns={view.columns} rows={view.standaloneRows} />
        <Heading text="재무 (연초부터 누적)" /><Table label="재무 (연초부터 누적)" columns={view.columns} rows={view.cumulativeRows} />
      </>}
      {dart.disclosures.length > 0 && <><Heading text="최근 90일 공시" /><Table label="최근 90일 공시" columns={DISCLOSURE_COLUMNS} rows={view.disclosureRows} numeric={false} /></>}
    </>
  )
}
