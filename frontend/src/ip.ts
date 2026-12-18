// 연결 설정의 "이 PC 의 IP" 칸: 토스가 이 PC 의 IP 를 받는지 확인한다.
import type { components } from './api-types.gen'
import { send, type Result } from './api'
import { REASON_MESSAGES } from './reasons'

export type IpStatus = components['schemas']['IpStatus']
type IpCheckRequest = components['schemas']['IpCheckRequest']
export type IpCheckAnswer = components['schemas']['IpCheckAnswer']

const SEOUL_TIME: Intl.DateTimeFormat = new Intl.DateTimeFormat('sv-SE', {
  timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
})

// 서버의 시각(UTC)을 한국 시각 "YYYY-MM-DD HH:MM" 으로 보여 준다.
export function formatCheckedAt(checkedAt: string): string {
  return SEOUL_TIME.format(new Date(checkedAt))
}

export function checkIp(password: string): Promise<Result<IpCheckAnswer>> {
  const request: IpCheckRequest = { password }
  return send<IpCheckAnswer>('POST', '/api/connection/ip-check', request, REASON_MESSAGES)
}
