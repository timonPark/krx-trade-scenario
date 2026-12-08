import { afterEach, expect, test, vi, type Mock } from 'vitest'
import { fetchMe, logIn, logOut, type LoggedInAccount } from '../src/auth'

afterEach(() => vi.unstubAllGlobals())

function answer(status: number, body: unknown = null): Mock {
  const fetchMock: Mock = vi.fn(async () => new Response(body === null ? null : JSON.stringify(body), { status }))
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

function failNetwork(): void {
  vi.stubGlobal('fetch', vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))))
}

const jiho: LoggedInAccount = { id: 1, login_id: 'jiho', role: 'user' }

test('logIn 은 맞으면 계정을 돌려준다', async () => {
  const fetchMock: Mock = answer(200, jiho)

  expect(await logIn('jiho', 'pw')).toEqual({ kind: 'ok', account: jiho })
  expect(fetchMock).toHaveBeenCalledWith('/api/auth/login', expect.objectContaining({ method: 'POST' }))
})

test('logIn 은 틀리면 어느 쪽이 틀렸는지 말하지 않는다', async () => {
  answer(401, { reason: 'wrong_credentials' })

  expect(await logIn('jiho', 'x')).toEqual({ kind: 'refused', message: '아이디 또는 비밀번호가 맞지 않습니다' })
})

test('logIn 은 정지된 계정을 알린다', async () => {
  answer(403, { reason: 'suspended' })

  expect(await logIn('jiho', 'pw')).toEqual({ kind: 'refused', message: '정지된 계정입니다' })
})

test('logIn 은 서버 오류를 그대로 알린다', async () => {
  answer(500)

  expect(await logIn('jiho', 'pw')).toEqual({ kind: 'refused', message: '서버 응답 500' })
})

test('logIn 은 서버에 닿지 못하면 그렇게 알린다', async () => {
  failNetwork()

  expect(await logIn('jiho', 'pw')).toEqual({ kind: 'refused', message: '서버에 연결하지 못했습니다' })
})

test('fetchMe 는 로그인했으면 계정을, 로그인하지 않았거나 정지됐으면 null 을 돌려준다', async () => {
  answer(200, jiho)
  expect(await fetchMe()).toEqual(jiho)

  answer(401, { reason: 'not_logged_in' })
  expect(await fetchMe()).toBeNull()

  answer(403, { reason: 'suspended' })
  expect(await fetchMe()).toBeNull()
})

test('fetchMe 는 서버 오류를 던진다', async () => {
  answer(500)

  await expect(fetchMe()).rejects.toThrow('서버 응답 500')
})

test('logOut 은 서버에 로그아웃을 보낸다', async () => {
  const fetchMock: Mock = answer(204)

  await logOut()

  expect(fetchMock).toHaveBeenCalledWith('/api/auth/logout', expect.objectContaining({ method: 'POST' }))
})

test('logOut 은 서버가 실패하면 던진다', async () => {
  answer(500)

  await expect(logOut()).rejects.toThrow('서버 응답 500')
})
