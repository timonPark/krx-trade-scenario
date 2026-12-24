// 서버가 돌려주는 이유(거절의 reason, 받지 못한 항목의 reason) → 화면 문구. 문구 표는 여기 하나다.
// 서버가 이유를 더하면 api-types.gen.ts 가 바뀌고, 여기에 문구를 넣기 전까지 타입 검사가 실패한다.
// 같은 이유를 다르게 말해야 하는 화면은 이 표를 펼치고 그 이유만 덮어쓴다.
import type { components } from './api-types.gen'

export type RefusalReason = components['schemas']['Refusal']['reason']
export type MissingReason = components['schemas']['MissingItem']['reason']
export type RejectionReason = NonNullable<components['schemas']['StrategyRequest']['reason']>
// 공통 문구가 없는 이유. not_logged_in 은 문구 대신 로그인 화면으로 가고, invalid_request 는
// 화면마다 뜻이 다르며(종목 자료: 종목코드), too_few_candles 는 일봉 수를 넣어 만든다.
type ScreenOwnedReason = 'not_logged_in' | 'invalid_request' | 'too_few_candles'
export type Reason = Exclude<RefusalReason | MissingReason, ScreenOwnedReason>

export const REASON_MESSAGES: Record<Reason, string> = {
  wrong_credentials: '아이디 또는 비밀번호가 맞지 않습니다',
  suspended: '정지된 계정입니다',
  wrong_password: '비밀번호가 맞지 않습니다',
  no_toss_key: '토스 키를 먼저 넣어 주세요',
  toss_key_locked: '토스 키를 쓰려면 다시 로그인해 주세요',
  unknown_account: '고른 계좌가 토스증권의 계좌 목록에 없습니다',
  invalid_key: '토스 키가 더는 유효하지 않습니다. 키를 다시 넣어 주세요',
  ip_not_allowed: '토스증권이 이 PC 의 IP 를 허용하지 않습니다. 토스증권에 이 PC 의 IP 를 등록한 뒤 다시 시도해 주세요',
  no_account: '주문할 수 있는 계좌가 없습니다',
  stock_not_found: '토스증권에 없는 종목입니다',
  unreachable: '토스증권에 연결하지 못했습니다',
  invalid_token: '봇 토큰이 맞지 않습니다',
  chat_not_found: '대화방을 찾을 수 없습니다',
  no_dart_key: 'DART 키가 없습니다',
  dart_unreachable: 'DART 에 연결하지 못했습니다',
  dart_key_refused: 'DART 가 키를 받지 않습니다. KRX_DART_KEY 를 확인해 주세요',
  dart_limit: 'DART 호출 한도를 넘었습니다. 나중에 다시 해 주세요',
  dart_failed: 'DART 가 자료를 주지 않았습니다. 잠시 뒤 다시 해 주세요',
  not_in_dart: 'DART 에 없는 종목입니다',
  no_report: '보고서가 아직 없습니다',
  not_in_report: '보고서에 없습니다',
  no_previous_report: '앞 분기 보고서가 없어 분기 단독값을 구할 수 없습니다',
  naver_unreachable: '네이버 증권에 연결하지 못했습니다',
  naver_failed: '네이버 증권이 자료를 주지 않았습니다. 잠시 뒤 다시 해 주세요',
  naver_changed: '네이버 증권의 응답 모양이 바뀌었습니다',
  naver_no_data: '네이버 증권에 수급 자료가 없습니다',
  request_not_found: '전략 요청을 찾을 수 없습니다',
}

// 작성 불가의 사유 → 결론 아래에 보이는 문구. 어떤 값이었는지는 판정 표의 줄이 말한다.
export const REJECTION_MESSAGES: Record<RejectionReason, string> = {
  stock_not_found: '토스증권에 없는 종목입니다. 종목코드를 확인해 주세요',
  few_trading_days: '거래한 날이 모자랍니다',
  no_data: '판정에 필요한 자료를 받지 못했습니다 (자료 없음)',
  writing_failed: '작성 실패입니다. 종목이 기준에 어긋난 것은 아닙니다. 다시 요청해 주세요',
}
