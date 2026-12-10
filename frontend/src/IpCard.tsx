import { useState, type ReactElement } from 'react'
import { checkIp, formatCheckedAt, type IpCheckAnswer, type IpStatus } from './ip'
import type { TossResult } from './toss'

const ALLOWED_TEXT: string = '토스가 이 IP 의 호출을 받습니다'
const DENIED_TEXT: string = '토스가 이 IP 의 호출을 받지 않습니다. 토스증권에 이 IP 를 등록해 주세요'
type IpForm = {
  status: IpStatus
  password: string
  setPassword: (value: string) => void
  error: string | null
  sending: boolean
  submit: () => Promise<void>
}

export default function IpCard({ initialStatus, tossConnected }: { initialStatus: IpStatus; tossConnected: boolean }): ReactElement {
  const form: IpForm = useIpForm(initialStatus)
  return (
    <section className="card" aria-labelledby="ip-title">
      <h2 id="ip-title">이 PC 의 IP</h2>
      <LastCheck status={form.status} />
      {tossConnected ? <IpCheckFields form={form} /> : <p className="sub">토스 키를 먼저 넣어 주세요</p>}
      {form.error && <div className="note danger" role="alert">{form.error}</div>}
    </section>
  )
}

// 마지막 확인 결과. 확인한 적이 없으면 아무것도 보이지 않는다.
function LastCheck({ status }: { status: IpStatus }): ReactElement | null {
  if (status.allowed === null || status.checked_at === null) return null
  return (
    <div className={status.allowed ? 'note ok' : 'note danger'}>
      <div>{status.allowed ? ALLOWED_TEXT : DENIED_TEXT}</div>
      {status.address && <div>현재 공인 IP <strong>{status.address}</strong></div>}
      <div>확인한 시각 <span>{formatCheckedAt(status.checked_at)}</span></div>
    </div>
  )
}

function IpCheckFields({ form }: { form: IpForm }): ReactElement {
  return (
    <>
      <label htmlFor="ip-password">현재 비밀번호</label>
      <input id="ip-password" type="password" autoComplete="current-password" value={form.password} onChange={(e) => form.setPassword(e.target.value)} />
      <div className="row actions">
        <button className="btn" disabled={form.sending} onClick={() => void form.submit()}>토스 허용 여부 확인</button>
      </div>
    </>
  )
}

type Sending = { sending: boolean; whileSending: (work: () => Promise<void>) => Promise<void> }

// 요청 하나가 끝날 때까지 버튼을 막는다. 요청이 예외로 끝나도 막힌 채 남지 않는다.
function useSending(): Sending {
  const [sending, setSending] = useState<boolean>(false)
  async function whileSending(work: () => Promise<void>): Promise<void> {
    setSending(true)
    try {
      await work()
    } finally {
      setSending(false)
    }
  }
  return { sending, whileSending }
}

// 확인에 성공하면 결과를 바꾸고 비밀번호 칸을 비운다. 실패하면 전의 결과를 그대로 두고 이유를 보여 준다.
function useIpForm(initialStatus: IpStatus): IpForm {
  const [status, setStatus] = useState<IpStatus>(initialStatus)
  const [password, setPassword] = useState<string>('')
  const [error, setError] = useState<string | null>(null)
  const { sending, whileSending }: Sending = useSending()

  function apply(result: TossResult<IpCheckAnswer>): void {
    if (result.kind === 'refused') return setError(result.message)
    setError(null)
    setStatus(result.body)
    setPassword('')
  }

  async function submit(): Promise<void> {
    if (password === '') return setError('현재 비밀번호를 입력해 주세요')
    await whileSending(async () => apply(await checkIp(password)))
  }

  return { status, password, setPassword, error, sending, submit }
}
