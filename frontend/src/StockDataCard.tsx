import { useState, type ChangeEvent, type ReactElement } from 'react'
import type { Result } from './api'
import { formatCheckedAt } from './ip'
import NoteView from './NoteView'
import { describeMissing, formatNumber, INDICATOR_ROWS, isStockCode, readStockData, type DailyCandle, type IndicatorRow, type MissingItem, type StockData } from './stock'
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

function StockDataView({ data }: { data: StockData }): ReactElement {
  return (
    <>
      {data.price && (
        <div>
          <div>{data.stock_code} 현재가 <strong>{`${data.price.price.toLocaleString('ko-KR')}원`}</strong></div>
          <div className="sub">받은 시각 <span>{formatCheckedAt(data.price.at)}</span></div>
        </div>
      )}
      {data.daily.length > 0 && <DailyTable candles={data.daily.slice(-5).reverse()} />}
      <IndicatorTable data={data} />
      {data.missing.length > 0 && (
        <div className="note danger">
          <div>받지 못한 자료</div>
          <ul>{data.missing.map((item: MissingItem) => <li key={item.item}>{describeMissing(item, data.daily.length)}</li>)}</ul>
        </div>
      )}
    </>
  )
}

const DAILY_COLUMNS: string[] = ['날짜', '시가', '고가', '저가', '종가', '거래량']

// 최근 5거래일 일봉. 최신이 위.
function DailyTable({ candles }: { candles: DailyCandle[] }): ReactElement {
  return (
    <div className="tbl">
      <table aria-label="최근 5거래일 일봉">
        <thead><tr>{DAILY_COLUMNS.map((name: string, i: number) => <th key={name} className={i > 0 ? 'num' : undefined}>{name}</th>)}</tr></thead>
        <tbody>
          {candles.map((c: DailyCandle) => (
            <tr key={c.day}>
              <td>{c.day}</td>
              {[c.open, c.high, c.low, c.close, c.volume].map((value: number, i: number) => <td key={i} className="num">{formatNumber(value)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// 지표 표. 계산할 수 없는 지표는 "계산할 수 없음".
function IndicatorTable({ data }: { data: StockData }): ReactElement {
  return (
    <div className="tbl">
      <table aria-label="지표">
        <tbody>
          {INDICATOR_ROWS.map((row: IndicatorRow) => {
            const value: number | null = data.indicators[row.key] ?? null
            return <tr key={row.key}><td>{row.label}</td><td className="num">{value === null ? '계산할 수 없음' : row.format(value)}</td></tr>
          })}
        </tbody>
      </table>
    </div>
  )
}
