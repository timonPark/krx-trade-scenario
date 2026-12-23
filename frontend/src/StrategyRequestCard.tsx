import { useEffect, useRef, useState, type ChangeEvent, type ReactElement } from 'react'
import type { Result } from './api'
import { Heading, Notice, Pending } from './design'
import NoteView from './NoteView'
import { STOCK_CODE_REFUSAL, toStockCode } from './stock'
import { checkReady, LINE_COLUMNS, lineRows, nameMissing, requestStrategy, themeText, timeText, toConclusion, type Conclusion, type Readiness, type StrategyRequest, type ThemeText } from './strategyRequest'
import { useSubmit, type Note, type Submit } from './submit'
import Table from './Table'

type RequestForm = Readonly<{
  stockCode: string
  changeStockCode: (value: string) => void
  result: StrategyRequest | null
  note: Note
  sending: boolean
  submit: () => void
}>

export default function StrategyRequestCard(): ReactElement {
  const form: RequestForm = useRequestForm()
  return (
    <section className="card" aria-labelledby="request-title">
      <h2 id="request-title">새 전략 요청</h2>
      <label htmlFor="request-code">전략을 쓸 종목코드</label>
      <div className="row">
        <input id="request-code" type="text" className="stock-code request-code" maxLength={6} value={form.stockCode} onChange={(e: ChangeEvent<HTMLInputElement>) => form.changeStockCode(e.target.value.trim())} />
        <button className="btn primary" disabled={form.sending} onClick={form.submit}>전략 작성 요청</button>
      </div>
      <p className="hint">요청하면 먼저 전략을 쓸 수 있는 종목인지 판정합니다. 지금은 종목코드와 일봉 수(120거래일 이상)를 봅니다. 주문은 하지 않습니다.</p>
      <NoteView note={form.note} />
      {form.sending && <Pending label="판정하고 있습니다…" />}
      {form.result && <RequestResult request={form.result} />}
    </section>
  )
}

type ReadyNote = Readonly<{ note: Note; dismiss: () => void }>

// 한 번이라도 요청하면(dismiss) 그 답이 더 새것이므로, 화면을 열 때 받은 안내는 늦게 와도 보이지 않는다.
function useReadyNote(): ReadyNote {
  const [note, setNote] = useState<Note>(null)
  const [dismissed, setDismissed] = useState<boolean>(false)
  useEffect(() => {
    void checkReady().then((ready: Result<Readiness>): void => setNote(ready.kind === 'refused' ? { kind: 'danger', text: ready.message } : null))
  }, [])
  return { note: dismissed ? null : note, dismiss: (): void => setDismissed(true) }
}

type Asking = Readonly<{ result: StrategyRequest | null; forget: () => void; ask: (stockCode: string) => Promise<void> }>

// 판정하는 사이 종목코드를 고치면(forget) 늦게 온 앞 요청의 결과는 버린다.
function useAsking(refuse: Submit['refuse']): Asking {
  const [result, setResult] = useState<StrategyRequest | null>(null)
  const current: { current: number } = useRef<number>(0)

  function forget(): void {
    current.current += 1
    setResult(null)
  }

  async function ask(stockCode: string): Promise<void> {
    const id: number = current.current
    const answer: Result<StrategyRequest> = await requestStrategy(stockCode)
    if (current.current !== id) return
    if (answer.kind === 'refused') refuse(answer.message)
    else setResult(answer.body)
  }

  return { result, forget, ask }
}

function useRequestForm(): RequestForm {
  const [stockCode, setStockCode] = useState<string>('')
  const ready: ReadyNote = useReadyNote()
  const form: Submit = useSubmit()
  const { result, forget, ask }: Asking = useAsking(form.refuse)

  function submit(): void {
    const asked: string | null = toStockCode(stockCode)
    forget()
    if (asked === null) return form.refuse(STOCK_CODE_REFUSAL)
    form.clear()
    ready.dismiss()
    void form.run(() => ask(asked))
  }

  function changeStockCode(value: string): void {
    setStockCode(value)
    forget()
  }

  return { stockCode, changeStockCode, result, note: form.note ?? ready.note, sending: form.sending, submit }
}

function StockTitle({ request }: { request: StrategyRequest }): ReactElement {
  return (
    <div>
      <h3 className="stock-title">{request.stock_name && `${request.stock_name} `}<span className="sub">{request.stock_code}</span></h3>
      {nameMissing(request) && <p className="sub">종목 이름을 받지 못했습니다</p>}
      <Themes text={themeText(request)} />
      <p className="sub">{timeText(request)}</p>
    </div>
  )
}

function Themes({ text }: { text: ThemeText | null }): ReactElement | null {
  if (text === null) return null
  if (text.rest === '') return <p className="sub">{text.shown}</p>
  return <details className="sub"><summary>{text.shown}</summary>{text.rest}</details>
}

// 결론과 이유가 먼저, 근거가 되는 표가 뒤에 온다.
function RequestResult({ request }: { request: StrategyRequest }): ReactElement {
  const conclusion: Conclusion = toConclusion(request)
  return (
    <>
      <div className="row between">
        <StockTitle request={request} />
        <span className={request.status === 'rejected' ? 'pill no' : 'pill'}>{conclusion.pill}</span>
      </div>
      <Notice tone={conclusion.tone} title={conclusion.title} lines={conclusion.lines} />
      <Heading text="작성 가능 판정" />
      <Table label="작성 가능 판정" columns={LINE_COLUMNS} rows={lineRows(request)} numeric={false} />
      <p className="hint">이 요청과 판정 결과는 실행 기록에 남습니다. 같은 종목도 나중에 다시 요청할 수 있습니다.</p>
    </>
  )
}
