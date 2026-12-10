// 연결 설정의 "이 PC 의 IP" 칸: 토스가 이 PC 의 IP 를 받는지 확인한다.
import type { components } from './api-types.gen'
import { callWithRefusals, type TossResult } from './toss'

export type IpStatus = components['schemas']['IpStatus']
type IpCheckRequest = components['schemas']['IpCheckRequest']
export type IpCheckAnswer = components['schemas']['IpCheckAnswer']

const IP_REFUSALS: Record<string, string> = {
  wrong_password: '비밀번호가 맞지 않습니다',
  no_toss_key: '토스 키를 먼저 넣어 주세요',
  invalid_key: '토스 키가 더는 유효하지 않습니다. 키를 다시 넣어 주세요',
  unreachable: '토스증권에 연결하지 못했습니다',
}
const SEOUL_TIME: Intl.DateTimeFormat = new Intl.DateTimeFormat('sv-SE', {
  timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
})

// 서버의 시각(UTC)을 한국 시각 "YYYY-MM-DD HH:MM" 으로 보여 준다.
export function formatCheckedAt(checkedAt: string): string {
  return SEOUL_TIME.format(new Date(checkedAt))
}

export function checkIp(password: string): Promise<TossResult<IpCheckAnswer>> {
  const request: IpCheckRequest = { password }
  return callWithRefusals<IpCheckAnswer>('POST', '/api/connection/ip-check', request, IP_REFUSALS)
}
