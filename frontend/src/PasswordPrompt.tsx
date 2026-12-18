// 현재 비밀번호 칸과 버튼 하나. 상태는 passwordPromptForm.ts 의 usePasswordPrompt 가 갖는다.
import type { ChangeEvent, ReactElement } from 'react'
import type { PasswordPromptForm } from './passwordPromptForm'

type PasswordPromptProps = { id: string; label: string; button: string; form: PasswordPromptForm }

export default function PasswordPrompt({ id, label, button, form }: PasswordPromptProps): ReactElement {
  return (
    <>
      <label htmlFor={id}>{label}</label>
      <input id={id} type="password" autoComplete="current-password" value={form.password} onChange={(e: ChangeEvent<HTMLInputElement>): void => form.setPassword(e.target.value)} />
      <div className="row actions">
        <button className="btn" disabled={form.sending} onClick={(): void => void form.submit()}>{button}</button>
      </div>
    </>
  )
}
