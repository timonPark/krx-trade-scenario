import { afterEach, expect, test, vi } from 'vitest'
import { getHealth } from '../src/api'

afterEach(() => vi.unstubAllGlobals())

test('getHealth 는 서버가 준 상태를 그대로 돌려준다', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ status: 'ok', dry_run: true }))))

  expect(await getHealth()).toEqual({ status: 'ok', dry_run: true })
})

test('getHealth 는 서버가 실패로 답하면 오류를 던진다', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response('', { status: 500 })))

  await expect(getHealth()).rejects.toThrow('서버 응답 500')
})
