// 토스증권 칸 안의 "매수 가능 금액" 줄. 토스 키를 넣은 뒤에만 보인다.
import { useState, type ReactElement } from 'react'
import { describeBuyingPower, readBuyingPower, type BuyingPower } from './buyingPower'
import NoteView from './NoteView'
import PasswordPrompt from './PasswordPrompt'
import { usePasswordPrompt, type PasswordPromptForm } from './passwordPromptForm'

type BuyingPowerForm = {
  shown: string | null
  prompt: PasswordPromptForm
}

export default function BuyingPowerRow(): ReactElement {
  const form: BuyingPowerForm = useBuyingPowerForm()
  return (
    <fieldset className="choice">
      <legend>매수 가능 금액</legend>
      <PasswordPrompt id="buying-power-password" label="현재 비밀번호 (금액을 볼 때마다 넣습니다)" button="매수 가능 금액 보기" form={form.prompt} />
      {form.shown && <p className="sub"><strong>{form.shown}</strong></p>}
      <NoteView note={form.prompt.note} />
    </fieldset>
  )
}

// 성공하면 금액을 보이고 비밀번호 칸을 비운다. 실패하면 앞의 금액을 지우고 이유를 보인다.
function useBuyingPowerForm(): BuyingPowerForm {
  const [shown, setShown] = useState<string | null>(null)
  const prompt: PasswordPromptForm = usePasswordPrompt<BuyingPower>({
    send: readBuyingPower,
    onAccepted: (body: BuyingPower): void => setShown(describeBuyingPower(body)),
    onRefused: (): void => setShown(null),
  })
  return { shown, prompt }
}
