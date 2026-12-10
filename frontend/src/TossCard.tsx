import { useState, type ReactElement } from 'react'
import { listTossAccounts, saveToss, type TossAccountOption, type TossKeyFields, type TossResult, type TossStatus } from './toss'

const SAVED_PLACEHOLDER: string = '저장됨 · 다시 볼 수 없고 교체만 됩니다'
const PASSWORD_LABEL: string = '현재 비밀번호 (키를 암호화하는 데 씁니다)'
type Note = { kind: 'ok' | 'danger'; text: string } | null
type TossInputs = TossKeyFields & {
  setClientId: (value: string) => void
  setClientSecret: (value: string) => void
  setPassword: (value: string) => void
  clear: () => void
}
type TossChoice = {
  options: TossAccountOption[] | null
  chosenRef: string | null
  setChosenRef: (value: string | null) => void
  setOptions: (value: TossAccountOption[] | null) => void
}
type Feedback = {
  note: Note
  setNote: (value: Note) => void
  sending: boolean
  refuse: (message: string) => void
  whileSending: (work: () => Promise<void>) => Promise<void>
}
type TossSave = { status: TossStatus; save: (accountRef: string) => Promise<void> }
type TossActions = { submit: () => Promise<void>; saveChosen: () => Promise<void> }
type TossForm = TossInputs & TossChoice & TossActions & { status: TossStatus; note: Note; sending: boolean }

export default function TossCard({ initialStatus, onConnected }: { initialStatus: TossStatus; onConnected: () => void }): ReactElement {
  const form: TossForm = useTossForm(initialStatus, onConnected)
  return (
    <section className="card" aria-labelledby="toss-title">
      <div className="row between">
        <h2 id="toss-title">토스증권 Open API</h2>
        <span className={form.status.connected ? 'pill on' : 'pill'}>{form.status.connected ? '연결됨' : '미입력'}</span>
      </div>
      {form.status.brokerage_account && <p className="sub">사용할 계좌 <strong>{form.status.brokerage_account}</strong></p>}
      <TossFields form={form} />
      <div className="row actions">
        <button className="btn primary" disabled={form.sending} onClick={() => void form.submit()}>저장하고 연결 확인</button>
      </div>
      {form.options && <AccountChoice form={form} />}
      {form.note && <div className={`note ${form.note.kind}`} role={form.note.kind === 'danger' ? 'alert' : 'status'}>{form.note.text}</div>}
    </section>
  )
}

function TossFields({ form }: { form: TossForm }): ReactElement {
  const saved: boolean = form.status.connected
  return (
    <>
      <label htmlFor="toss-client-id">client_id</label>
      <input id="toss-client-id" type="text" autoComplete="off" value={form.clientId} placeholder={saved ? SAVED_PLACEHOLDER : 'tsck_live_…'} onChange={(e) => form.setClientId(e.target.value)} />
      <label htmlFor="toss-client-secret">client_secret</label>
      <input id="toss-client-secret" type="password" autoComplete="off" value={form.clientSecret} placeholder={saved ? SAVED_PLACEHOLDER : '입력하면 다시 보여 주지 않습니다'} onChange={(e) => form.setClientSecret(e.target.value)} />
      <label htmlFor="toss-password">{PASSWORD_LABEL}</label>
      <input id="toss-password" type="password" autoComplete="current-password" value={form.password} onChange={(e) => form.setPassword(e.target.value)} />
    </>
  )
}

// 계좌가 여럿일 때만 보인다. 고르기 전에는 저장하지 않는다.
function AccountChoice({ form }: { form: TossForm }): ReactElement {
  return (
    <fieldset className="choice">
      <legend>계좌가 여럿입니다. 주문에 쓸 계좌를 골라 주세요</legend>
      {(form.options ?? []).map((option: TossAccountOption) => (
        <label key={option.account_ref} className="row">
          <input type="radio" name="toss-account" checked={form.chosenRef === option.account_ref} onChange={() => form.setChosenRef(option.account_ref)} />
          {`${option.brokerage_account} · ${option.kind}`}
        </label>
      ))}
      <button className="btn primary" disabled={form.sending || form.chosenRef === null} onClick={() => void form.saveChosen()}>이 계좌로 저장</button>
    </fieldset>
  )
}

function useTossInputs(): TossInputs {
  const [clientId, setClientId] = useState<string>('')
  const [clientSecret, setClientSecret] = useState<string>('')
  const [password, setPassword] = useState<string>('')
  function clear(): void {
    setClientId('')
    setClientSecret('')
    setPassword('')
  }
  return { clientId, clientSecret, password, setClientId, setClientSecret, setPassword, clear }
}

function useTossChoice(): TossChoice {
  const [options, setOptions] = useState<TossAccountOption[] | null>(null)
  const [chosenRef, setChosenRef] = useState<string | null>(null)
  return { options, chosenRef, setChosenRef, setOptions }
}

function useFeedback(): Feedback {
  const [note, setNote] = useState<Note>(null)
  const [sending, setSending] = useState<boolean>(false)
  function refuse(message: string): void {
    setNote({ kind: 'danger', text: message })
  }
  // 요청 하나가 끝날 때까지 버튼을 막는다. 요청이 예외로 끝나도 막힌 채 남지 않는다.
  async function whileSending(work: () => Promise<void>): Promise<void> {
    setSending(true)
    try {
      await work()
    } finally {
      setSending(false)
    }
  }
  return { note, setNote, sending, refuse, whileSending }
}

function trimmedFields(inputs: TossInputs): TossKeyFields {
  return { clientId: inputs.clientId.trim(), clientSecret: inputs.clientSecret.trim(), password: inputs.password }
}

// 고른 계좌로 저장한다. 성공하면 입력 칸과 계좌 목록을 비우고, 실패하면 넣은 값을 그대로 둔다.
function useTossSave(initialStatus: TossStatus, inputs: TossInputs, choice: TossChoice, feedback: Feedback, onConnected: () => void): TossSave {
  const [status, setStatus] = useState<TossStatus>(initialStatus)
  async function save(accountRef: string): Promise<void> {
    const result: TossResult<TossStatus> = await saveToss(trimmedFields(inputs), accountRef)
    if (result.kind === 'refused') return feedback.refuse(result.message)
    setStatus(result.body)
    onConnected()
    inputs.clear()
    choice.setOptions(null)
    feedback.setNote({ kind: 'ok', text: '토스증권에 연결했습니다.' })
  }
  return { status, save }
}

// 계좌가 하나면 바로 저장하고, 여럿이면 목록을 보여 고르게 한다.
function useChooseOrSave(choice: TossChoice, feedback: Feedback, save: (accountRef: string) => Promise<void>): (listed: TossResult<TossAccountOption[]>) => Promise<void> {
  return async function chooseOrSave(listed: TossResult<TossAccountOption[]>): Promise<void> {
    if (listed.kind === 'refused') return feedback.refuse(listed.message)
    if (listed.body.length === 1) return save(listed.body[0].account_ref)
    feedback.setNote(null)
    choice.setChosenRef(null)
    choice.setOptions(listed.body)
  }
}

function useTossActions(inputs: TossInputs, choice: TossChoice, feedback: Feedback, save: (accountRef: string) => Promise<void>): TossActions {
  const chooseOrSave: (listed: TossResult<TossAccountOption[]>) => Promise<void> = useChooseOrSave(choice, feedback, save)
  async function submit(): Promise<void> {
    const fields: TossKeyFields = trimmedFields(inputs)
    if (fields.clientId === '' || fields.clientSecret === '' || fields.password === '') return feedback.refuse('토스 키와 현재 비밀번호를 입력해 주세요')
    choice.setOptions(null)
    await feedback.whileSending(async () => chooseOrSave(await listTossAccounts(fields)))
  }
  async function saveChosen(): Promise<void> {
    const chosenRef: string | null = choice.chosenRef
    if (chosenRef !== null) await feedback.whileSending(() => save(chosenRef))
  }
  return { submit, saveChosen }
}

// 키를 고치면 앞의 키로 받은 계좌 목록을 치운다. 다른 키의 계좌를 고르지 않게 한다.
function forgettingChoice(choice: TossChoice, setter: (value: string) => void): (value: string) => void {
  return (value: string): void => {
    choice.setOptions(null)
    setter(value)
  }
}

function useTossForm(initialStatus: TossStatus, onConnected: () => void): TossForm {
  const typed: TossInputs = useTossInputs()
  const choice: TossChoice = useTossChoice()
  const inputs: TossInputs = { ...typed, setClientId: forgettingChoice(choice, typed.setClientId), setClientSecret: forgettingChoice(choice, typed.setClientSecret) }
  const feedback: Feedback = useFeedback()
  const { status, save }: TossSave = useTossSave(initialStatus, inputs, choice, feedback, onConnected)
  const actions: TossActions = useTossActions(inputs, choice, feedback, save)
  return { ...inputs, ...choice, ...actions, status, note: feedback.note, sending: feedback.sending }
}
