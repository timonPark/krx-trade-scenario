import { useState, type ReactElement } from 'react'
import { checkIp, formatCheckedAt, type IpCheckAnswer, type IpStatus } from './ip'
import NoteView from './NoteView'
import PasswordPrompt from './PasswordPrompt'
import { usePasswordPrompt, type PasswordPromptForm } from './passwordPromptForm'

const ALLOWED_TEXT: string = '토스가 이 IP 의 호출을 받습니다'
const DENIED_TEXT: string = '토스가 이 IP 의 호출을 받지 않습니다. 토스증권에 이 IP 를 등록해 주세요'
type IpForm = {
  status: IpStatus
  prompt: PasswordPromptForm
}

export default function IpCard({ initialStatus, tossConnected }: { initialStatus: IpStatus; tossConnected: boolean }): ReactElement {
  const form: IpForm = useIpForm(initialStatus)
  return (
    <section className="card" aria-labelledby="ip-title">
      <h2 id="ip-title">이 PC 의 IP</h2>
      <LastCheck status={form.status} />
      {tossConnected ? <PasswordPrompt id="ip-password" label="현재 비밀번호" button="토스 허용 여부 확인" form={form.prompt} /> : <p className="sub">토스 키를 먼저 넣어 주세요</p>}
      <NoteView note={form.prompt.note} />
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

// 확인에 성공하면 결과를 바꾸고 비밀번호 칸을 비운다. 실패하면 전의 결과를 그대로 두고 이유를 보여 준다.
function useIpForm(initialStatus: IpStatus): IpForm {
  const [status, setStatus] = useState<IpStatus>(initialStatus)
  const prompt: PasswordPromptForm = usePasswordPrompt<IpCheckAnswer>({ send: checkIp, onAccepted: setStatus })
  return { status, prompt }
}
