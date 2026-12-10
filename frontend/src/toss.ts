// 연결 설정의 토스증권 칸: 계좌 목록 받아 보기와 토스 키 저장. 저장한 키는 서버가 다시 돌려주지 않는다.
import type { components } from './api-types.gen'
import { send, type Result } from './api'

export type TossStatus = components['schemas']['TossStatus']
export type TossAccountOption = components['schemas']['TossAccountOption']
type TossKeyInput = components['schemas']['TossKeyInput']
type TossAccountOptions = components['schemas']['TossAccountOptions']
export type TossKeyFields = { clientId: string; clientSecret: string; password: string }

const TOSS_REFUSALS: Record<string, string> = {
  wrong_password: '비밀번호가 맞지 않습니다',
  invalid_key: '토스증권이 이 키를 받지 않습니다',
  ip_not_allowed: '토스증권이 이 PC 의 IP 를 허용하지 않습니다. 토스증권에 이 PC 의 IP 를 등록한 뒤 다시 시도해 주세요',
  no_account: '주문할 수 있는 계좌가 없습니다',
  unknown_account: '고른 계좌가 토스증권의 계좌 목록에 없습니다',
  unreachable: '토스증권에 연결하지 못했습니다',
}

function toKeyInput(fields: TossKeyFields): TossKeyInput {
  return { client_id: fields.clientId, client_secret: fields.clientSecret, password: fields.password }
}

// 그 키로 고를 수 있는 계좌를 받는다. 서버는 아무것도 저장하지 않는다.
export async function listTossAccounts(fields: TossKeyFields): Promise<Result<TossAccountOption[]>> {
  const result: Result<TossAccountOptions> = await send<TossAccountOptions>('POST', '/api/connection/toss/accounts', toKeyInput(fields), TOSS_REFUSALS)
  return result.kind === 'ok' ? { kind: 'ok', body: result.body.accounts } : result
}

export function saveToss(fields: TossKeyFields, accountRef: string): Promise<Result<TossStatus>> {
  return send<TossStatus>('PUT', '/api/connection/toss', { ...toKeyInput(fields), account_ref: accountRef }, TOSS_REFUSALS)
}
