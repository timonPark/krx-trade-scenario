import { useState, type ReactElement } from 'react'
import type { Result } from './api'
import { saveTelegram, type TelegramStatus } from './connection'
import NoteView from './NoteView'
import { SAVED_PLACEHOLDER, useSubmit, type Note, type Submit } from './submit'

type TelegramInputs = {
  botToken: string
  chatId: string
  setBotToken: (value: string) => void
  setChatId: (value: string) => void
  clear: () => void
}
type TelegramForm = TelegramInputs & { connected: boolean; note: Note; sending: boolean; submit: () => Promise<void> }

export default function TelegramCard({ initiallyConnected }: { initiallyConnected: boolean }): ReactElement {
  const form: TelegramForm = useTelegramForm(initiallyConnected)
  return (
    <section className="card" aria-labelledby="telegram-title">
      <div className="row between">
        <h2 id="telegram-title">텔레그램 알림</h2>
        <span className={form.connected ? 'pill on' : 'pill'}>{form.connected ? '연결됨' : '미입력'}</span>
      </div>
      <TelegramFields form={form} />
      <div className="row actions">
        <button className="btn" disabled={form.sending} onClick={() => void form.submit()}>저장하고 시험 메시지 보내기</button>
      </div>
      <NoteView note={form.note} />
    </section>
  )
}

function TelegramFields({ form }: { form: TelegramForm }): ReactElement {
  return (
    <>
      <label htmlFor="telegram-bot-token">봇 토큰</label>
      <input id="telegram-bot-token" type="password" autoComplete="off" value={form.botToken} placeholder={form.connected ? SAVED_PLACEHOLDER : 'BotFather 가 준 토큰'} onChange={(e) => form.setBotToken(e.target.value)} />
      <label htmlFor="telegram-chat-id">대화방 ID</label>
      <input id="telegram-chat-id" type="text" autoComplete="off" value={form.chatId} placeholder={form.connected ? SAVED_PLACEHOLDER : '예: 123456789'} onChange={(e) => form.setChatId(e.target.value)} />
    </>
  )
}

function useTelegramInputs(): TelegramInputs {
  const [botToken, setBotToken] = useState<string>('')
  const [chatId, setChatId] = useState<string>('')
  function clear(): void {
    setBotToken('')
    setChatId('')
  }
  return { botToken, chatId, setBotToken, setChatId, clear }
}

// 입력 값과 저장 결과. 성공하면 입력 칸을 비우고, 실패하면 넣은 값을 그대로 둔다.
function useTelegramForm(initiallyConnected: boolean): TelegramForm {
  const [connected, setConnected] = useState<boolean>(initiallyConnected)
  const inputs: TelegramInputs = useTelegramInputs()
  const { botToken, chatId }: TelegramInputs = inputs
  const form: Submit = useSubmit()

  function applyResult(result: Result<TelegramStatus>): void {
    if (result.kind === 'refused') return form.refuse(result.message)
    setConnected(true)
    inputs.clear()
    form.ok('시험 메시지를 보냈습니다. 휴대폰에서 확인해 주세요.')
  }

  async function submit(): Promise<void> {
    if (botToken.trim() === '' || chatId.trim() === '') return form.refuse('봇 토큰과 대화방 ID 를 입력해 주세요')
    await form.run(async () => applyResult(await saveTelegram(botToken.trim(), chatId.trim())))
  }

  return { ...inputs, connected, note: form.note, sending: form.sending, submit }
}
