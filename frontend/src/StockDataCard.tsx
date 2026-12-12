import { useState, type ChangeEvent, type ReactElement } from 'react'
import type { Result } from './api'
import NoteView from './NoteView'
import { isStockCode, readStockData, type StockData } from './stock'
import { Heading, Notice, StatGrid } from './design'
import { toStockView, type StockView } from './stockView'
import { DISCLOSURE_COLUMNS, toFinanceView, type FinanceView } from './financeView'
import Table from './Table'
import { useSubmit, type Note, type Submit } from './submit'

type StockForm = {
  stockCode: string
  changeStockCode: (value: string) => void
  data: StockData | null
  note: Note
  sending: boolean
  submit: () => Promise<void>
}

// 종목코드를 넣고 "자료 보기"를 누르면 받은 자료와 받지 못한 자료가 보인다. 비밀번호는 묻지 않는다.
export default function StockDataCard(): ReactElement {
  const form: StockForm = useStockForm()
  return (
    <section className="card" aria-labelledby="stock-title">
      <h2 id="stock-title">종목 자료</h2>
      <label htmlFor="stock-code">종목코드</label>
      <div className="row">
        <input id="stock-code" inputMode="numeric" maxLength={6} value={form.stockCode} onChange={(e: ChangeEvent<HTMLInputElement>) => form.changeStockCode(e.target.value.trim())} />
        <button className="btn" disabled={form.sending} onClick={() => void form.submit()}>자료 보기</button>
      </div>
      <NoteView note={form.note} />
      {form.data && <StockDataView data={form.data} />}
    </section>
  )
}

// 새로 누르거나 종목코드를 고치면 앞의 자료를 지운다. 종목코드가 6자리 숫자가 아니면 서버에 보내지 않는다.
function useStockForm(): StockForm {
  const [stockCode, setStockCode] = useState<string>('')
  const [data, setData] = useState<StockData | null>(null)
  const form: Submit = useSubmit()

  function apply(result: Result<StockData>): void {
    if (result.kind === 'refused') return form.refuse(result.message)
    form.clear()
    setData(result.body)
  }

  async function submit(): Promise<void> {
    setData(null)
    if (!isStockCode(stockCode)) return form.refuse('종목코드는 숫자 6자리입니다')
    await form.run(async () => apply(await readStockData(stockCode)))
  }

  // 종목코드를 고치면 앞 종목의 자료를 지운다. 다른 종목의 값이 보이지 않게 한다.
  function changeStockCode(value: string): void {
    setStockCode(value)
    setData(null)
  }

  return { stockCode, changeStockCode, data, note: form.note, sending: form.sending, submit }
}

const DAILY_COLUMNS: string[] = ['날짜', '시가', '고가', '저가', '종가', '거래량']

// 받은 자료. 고정 데이터라 디자인 시스템 컴포넌트로 바로 그린다 (TRD 3장 "화면 그리기").
function StockDataView({ data }: { data: StockData }): ReactElement {
  const view: StockView = toStockView(data)
  return (
    <>
      <StatGrid items={view.stats} />
      {view.dailyRows.length > 0 && <><Heading text="최근 5거래일 일봉" /><Table label="최근 5거래일 일봉" columns={DAILY_COLUMNS} rows={view.dailyRows} /></>}
      <Heading text="지표" />
      <Table label="지표" columns={[]} rows={view.indicatorRows} />
      <FinanceTables data={data} />
      {view.missingLines.length > 0 && <Notice tone="danger" title="받지 못한 자료" lines={view.missingLines} />}
    </>
  )
}

// DART 의 재무(세 분기)와 최근 공시. 받은 것이 없으면 표를 그리지 않는다 (이유는 "받지 못한 자료"에).
function FinanceTables({ data }: { data: StockData }): ReactElement {
  const view: FinanceView = toFinanceView(data)
  return (
    <>
      {data.financials.length > 0 && <>
        <Heading text="재무 (분기 단독)" /><Table label="재무 (분기 단독)" columns={view.columns} rows={view.standaloneRows} />
        <Heading text="재무 (연초부터 누적)" /><Table label="재무 (연초부터 누적)" columns={view.columns} rows={view.cumulativeRows} />
      </>}
      {data.disclosures.length > 0 && <><Heading text="최근 90일 공시" /><Table label="최근 90일 공시" columns={DISCLOSURE_COLUMNS} rows={view.disclosureRows} numeric={false} /></>}
    </>
  )
}
