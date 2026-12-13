// 토스증권 칸 안의 "매수 가능 금액" 줄. 토스 키를 넣은 뒤에만 보인다.
import { useState, type ChangeEvent, type ReactElement } from 'react'
import type { Result } from './api'
import { describeBuyingPower, readBuyingPower, type BuyingPower } from './buyingPower'
import NoteView from './NoteView'
import { useSubmit, type Note, type Submit } from './submit'

type BuyingPowerForm = {
  shown: string | null
  password: string
  setPassword: (value: string) => void
  note: Note
  sending: boolean
  submit: () => Promise<void>
}

export default function BuyingPowerRow(): ReactElement {
  const form: BuyingPowerForm = useBuyingPowerForm()
  return (
    <fieldset className="choice">
      <legend>매수 가능 금액</legend>
      <label htmlFor="buying-power-password">현재 비밀번호 (금액을 볼 때마다 넣습니다)</label>
      <input id="buying-power-password" type="password" autoComplete="current-password" value={form.password} onChange={(e: ChangeEvent<HTMLInputElement>): void => form.setPassword(e.target.value)} />
      <div className="row actions">
        <button className="btn" disabled={form.sending} onClick={(): void => void form.submit()}>매수 가능 금액 보기</button>
      </div>
      {form.shown && <p className="sub"><strong>{form.shown}</strong></p>}
      <NoteView note={form.note} />
    </fieldset>
  )
}

// 성공하면 금액을 보이고 비밀번호 칸을 비운다. 실패하면 앞의 금액을 지우고 이유를 보인다.
function useBuyingPowerForm(): BuyingPowerForm {
  const [shown, setShown] = useState<string | null>(null)
  const [password, setPassword] = useState<string>('')
  const form: Submit = useSubmit()

  function apply(result: Result<BuyingPower>): void {
    if (result.kind === 'refused') {
      setShown(null)
      return form.refuse(result.message)
    }
    form.clear()
    setShown(describeBuyingPower(result.body))
    setPassword('')
  }

  async function submit(): Promise<void> {
    if (password === '') return form.refuse('현재 비밀번호를 입력해 주세요')
    await form.run(async () => apply(await readBuyingPower(password)))
  }

  return { shown, password, setPassword, note: form.note, sending: form.sending, submit }
}
