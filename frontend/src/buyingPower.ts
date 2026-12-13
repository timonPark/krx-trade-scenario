// 토스증권 칸의 "매수 가능 금액" 줄: 현재 비밀번호를 다시 넣어야 내 돈을 본다. 서버는 금액을 저장하지 않는다.
import type { components } from './api-types.gen'
import { send, type Result } from './api'

export type BuyingPower = components['schemas']['BuyingPower']
type BuyingPowerRequest = components['schemas']['BuyingPowerRequest']

const BUYING_POWER_REFUSALS: Record<string, string> = {
  wrong_password: '비밀번호가 맞지 않습니다',
  no_toss_key: '토스 키를 먼저 넣어 주세요',
  invalid_key: '토스 키가 더는 유효하지 않습니다. 키를 다시 넣어 주세요',
  ip_not_allowed: '토스증권이 이 PC 의 IP 를 허용하지 않습니다. 토스증권에 이 PC 의 IP 를 등록한 뒤 다시 시도해 주세요',
  unreachable: '토스증권에 연결하지 못했습니다',
}
const SEOUL_CLOCK: Intl.DateTimeFormat = new Intl.DateTimeFormat('sv-SE', {
  timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
})

// "매수 가능 금액 3,000,000원 · 14:05 기준" (기준 시각은 한국 시각).
export function describeBuyingPower(power: BuyingPower): string {
  const clock: string = SEOUL_CLOCK.format(new Date(power.checked_at))
  return `매수 가능 금액 ${power.amount.toLocaleString('ko-KR')}원 · ${clock} 기준`
}

export function readBuyingPower(password: string): Promise<Result<BuyingPower>> {
  const request: BuyingPowerRequest = { password }
  return send<BuyingPower>('POST', '/api/account/buying-power', request, BUYING_POWER_REFUSALS)
}
