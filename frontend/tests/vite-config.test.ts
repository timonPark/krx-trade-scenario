// scripts/dev-servers.sh 는 개발 화면이 떴는지 FRONTEND_URL 로 확인한다. Vite 가 그 주소에서 들어야 한다.
// localhost 로 두면 ::1 로 먼저 풀리는 PC 에서 IPv6 에만 들어 스크립트가 실패한다 (#41).
import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'
import config from '../vite.config'

function scriptFrontendHost(): string | undefined {
  const script: string = readFileSync(new URL('../../scripts/dev-servers.sh', import.meta.url), 'utf8')
  return script.match(/^FRONTEND_URL="http:\/\/([^:/"]+)/m)?.[1]
}

test('개발 화면은 dev-servers.sh 가 확인하는 주소에서 듣는다', (): void => {
  expect(scriptFrontendHost()).toBe('127.0.0.1')
  expect(config.server?.host).toBe(scriptFrontendHost())
})

test('미리보기도 127.0.0.1 에서 듣는다', (): void => {
  expect(config.preview?.host).toBe('127.0.0.1')
})
