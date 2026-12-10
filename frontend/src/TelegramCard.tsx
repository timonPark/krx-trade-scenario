import { useState, type ReactElement } from 'react'
import { saveTelegram, type SaveResult } from './connection'

const SAVED_PLACEHOLDER: string = '저장됨 · 다시 볼 수 없고 교체만 됩니다'
type Note = { kind: 'ok' | 'danger'; text: string } | null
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
      {form.note && <div className={`note ${form.note.kind}`} role={form.note.kind === 'danger' ? 'alert' : 'status'}>{form.note.text}</div>}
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
  const [note, setNote] = useState<Note>(null)
  const [sending, setSending] = useState<boolean>(false)

  function applyResult(result: SaveResult): void {
    if (result.kind === 'refused') return setNote({ kind: 'danger', text: result.message })
    setConnected(true)
    inputs.clear()
    setNote({ kind: 'ok', text: '시험 메시지를 보냈습니다. 휴대폰에서 확인해 주세요.' })
  }

  async function submit(): Promise<void> {
    if (botToken.trim() === '' || chatId.trim() === '') return setNote({ kind: 'danger', text: '봇 토큰과 대화방 ID 를 입력해 주세요' })
    setSending(true)
    applyResult(await saveTelegram(botToken.trim(), chatId.trim()))
    setSending(false)
  }

  return { ...inputs, connected, note, sending, submit }
}
