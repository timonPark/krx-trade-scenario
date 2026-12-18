// 현재 비밀번호를 다시 받아 요청 하나를 보내는 입력의 상태. 매수 가능 금액과 IP 확인이 함께 쓴다.
import { useState } from 'react'
import type { Result } from './api'
import { useSubmit, type Note, type Submit } from './submit'

const EMPTY_PASSWORD_TEXT: string = '현재 비밀번호를 입력해 주세요'

export type PasswordPromptForm = {
  password: string
  setPassword: (value: string) => void
  note: Note
  sending: boolean
  submit: () => Promise<void>
}

export type PasswordPromptRequest<T> = {
  send: (password: string) => Promise<Result<T>>
  onAccepted: (body: T) => void
  onRefused?: () => void
}

// 성공하면 안내를 지우고 비밀번호 칸을 비운다. 빈칸이거나 거절되면 이유를 보인다.
export function usePasswordPrompt<T>({ send, onAccepted, onRefused }: PasswordPromptRequest<T>): PasswordPromptForm {
  const [password, setPassword] = useState<string>('')
  const form: Submit = useSubmit()

  function apply(result: Result<T>): void {
    if (result.kind === 'refused') {
      onRefused?.()
      return form.refuse(result.message)
    }
    form.clear()
    onAccepted(result.body)
    setPassword('')
  }

  async function submit(): Promise<void> {
    if (password === '') return form.refuse(EMPTY_PASSWORD_TEXT)
    await form.run(async () => apply(await send(password)))
  }

  return { password, setPassword, note: form.note, sending: form.sending, submit }
}
