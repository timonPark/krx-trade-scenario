// 연결 설정: 계정의 토스·텔레그램·IP 상태와 텔레그램 저장. 저장한 값은 서버가 다시 돌려주지 않는다.
import type { components } from './api-types.gen'
import { getJson, send, type Result } from './api'
import { REASON_MESSAGES, type Reason } from './reasons'

export type Connection = components['schemas']['Connection']
type TelegramSetting = components['schemas']['TelegramSetting']
export type TelegramStatus = components['schemas']['TelegramStatus']

// 텔레그램을 부르는 칸이라 닿지 못함은 텔레그램 문구다.
const TELEGRAM_REFUSALS: Record<Reason, string> = {
  ...REASON_MESSAGES,
  unreachable: '텔레그램에 연결하지 못했습니다',
}

export function fetchConnection(): Promise<Connection> {
  return getJson<Connection>('/api/connection')
}

// 서버가 시험 메시지를 보내 보고, 전송되면 저장한다.
export function saveTelegram(botToken: string, chatId: string): Promise<Result<TelegramStatus>> {
  const setting: TelegramSetting = { bot_token: botToken, chat_id: chatId }
  return send<TelegramStatus>('PUT', '/api/connection/telegram', setting, TELEGRAM_REFUSALS)
}
