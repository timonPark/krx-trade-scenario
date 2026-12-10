// 연결 설정: 계정의 토스·텔레그램·IP 상태와 텔레그램 저장. 저장한 값은 서버가 다시 돌려주지 않는다.
import type { components } from './api-types.gen'

export type Connection = components['schemas']['Connection']
type TelegramSetting = components['schemas']['TelegramSetting']
type Refusal = components['schemas']['Refusal']
export type SaveResult = { kind: 'ok' } | { kind: 'refused'; message: string }

const TELEGRAM_REFUSALS: Record<string, string> = {
  invalid_token: '봇 토큰이 맞지 않습니다',
  chat_not_found: '대화방을 찾을 수 없습니다',
  unreachable: '텔레그램에 연결하지 못했습니다',
}

export async function fetchConnection(): Promise<Connection> {
  const response: Response = await fetch('/api/connection')
  if (!response.ok) throw new Error(`서버 응답 ${response.status}`)
  return (await response.json()) as Connection
}

function putTelegram(setting: TelegramSetting): Promise<Response> {
  return fetch('/api/connection/telegram', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(setting),
  })
}

async function telegramRefusal(response: Response): Promise<string> {
  const body: Refusal | null = await response.json().catch(() => null)
  return TELEGRAM_REFUSALS[body?.reason ?? ''] ?? `서버 응답 ${response.status}`
}

// 서버가 시험 메시지를 보내 보고, 전송되면 저장한다.
export async function saveTelegram(botToken: string, chatId: string): Promise<SaveResult> {
  const response: Response | null = await putTelegram({ bot_token: botToken, chat_id: chatId }).catch(() => null)
  if (response === null) return { kind: 'refused', message: '서버에 연결하지 못했습니다' }
  if (!response.ok) return { kind: 'refused', message: await telegramRefusal(response) }
  return { kind: 'ok' }
}
