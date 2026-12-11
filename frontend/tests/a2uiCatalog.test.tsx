// @vitest-environment jsdom
// AI 결과 화면의 길: AI 가 A2UI 로 화면 구성을 보내면 이 저장소의 카탈로그가 디자인 시스템 컴포넌트로 그린다.
// 값은 화면 구성에 쓰지 않고 데이터 경로로만 연결한다 (TRD 3장 "화면 그리기").
import { cleanup, render, screen, within } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import { MessageProcessor, type SurfaceModel } from '@a2ui/web_core'
import { A2uiSurface, type ReactCatalogComponent } from '@a2ui/react'
import { aiResultCatalog } from '../src/a2ui/catalog'

afterEach(cleanup)

// AI 가 보낼 법한 작성 가능 판정 결과: 수치 칸, 표, 안내 칸. 숫자는 모두 dataModel 에 있다.
const AI_COMPONENTS: object[] = [
  { id: 'root', component: 'Column', children: ['title', 'stats', 'checks', 'reason'] },
  { id: 'title', component: 'Heading', text: '작성 가능 판정' },
  { id: 'stats', component: 'StatGrid', items: { '@path': '/stats' } },
  { id: 'checks', component: 'Table', label: '확인 항목', columns: ['항목', '결과'], numeric: false, rows: { '@path': '/checks' } },
  { id: 'reason', component: 'Note', tone: 'danger', title: '불가 사유', lines: { '@path': '/reasons' } },
]
const DATA: object = {
  stats: [{ label: '20일 평균 거래대금', value: '84억 원' }],
  checks: [['거래대금', '통과'], ['매수 근거', '불가']],
  reasons: ['하락 추세, 지지 구간 없음'],
}

// AI 메시지를 처리해 그린다. 받지 않은 메시지의 오류 목록을 돌려준다 (그려진 것이 없으면 그리지 않는다).
function drawAiResult(components: object[] = AI_COMPONENTS, data: object = DATA): unknown[] {
  const processor: MessageProcessor<ReactCatalogComponent> = new MessageProcessor([aiResultCatalog])
  const errors: unknown[] = processor.processMessagesWithErrors({ version: '1.0', createSurface: { surfaceId: 'ai', catalogId: aiResultCatalog.id, components, dataModel: data } })
  const surface: SurfaceModel<ReactCatalogComponent> | undefined = processor.model.surfacesMap.get('ai')
  if (surface) render(<A2uiSurface surface={surface} />)
  return errors
}

function replaced(id: string, change: object): object[] {
  return AI_COMPONENTS.map((c: object) => ('id' in c && c.id === id ? { ...c, ...change } : c))
}

test('AI 가 보낸 A2UI 구성이 디자인 시스템 컴포넌트로 그려지고 값은 데이터에서 온다', async () => {
  drawAiResult()

  expect(await screen.findByRole('heading', { name: '작성 가능 판정' })).toBeTruthy()
  expect(screen.getByText('84억 원')).toBeTruthy()
  const table: HTMLElement = screen.getByRole('table', { name: '확인 항목' })
  expect(within(table).getAllByRole('row')).toHaveLength(3)
  expect(screen.getByText('하락 추세, 지지 구간 없음').closest('.note.danger')).toBeTruthy()
})

test.each([
  ['수치 칸', 'stats', { items: [{ label: '매수가', value: '1원' }] }],
  ['표', 'checks', { rows: [['가격', '206,500원']] }],
  ['안내 칸', 'reason', { lines: ['999,999원에 사세요'] }],
])('AI 가 %s 에 값을 데이터 경로 대신 직접 쓰면 받지 않는다', (_name: string, id: string, change: object) => {
  const errors: unknown[] = drawAiResult(replaced(id, change))

  expect(errors.length).toBeGreaterThan(0)
  expect(screen.queryByText(/원/)).toBeNull()
})

test('카탈로그에 없는 컴포넌트는 그리지 않는다', async () => {
  drawAiResult([...AI_COMPONENTS.slice(1), { id: 'root', component: 'Video', url: 'https://example.com/a.mp4' }])
  await new Promise((resolve: (value: unknown) => void) => setTimeout(resolve, 20))

  expect(document.querySelector('video, a2ui-video')).toBeNull()
})

test('데이터 경로가 엉뚱한 모양을 가리켜도 화면이 깨지지 않는다', async () => {
  drawAiResult(AI_COMPONENTS, { stats: [null, 'x'], checks: ['한 줄', [1, 2]], reasons: [{ a: 1 }] })

  expect(await screen.findByRole('heading', { name: '작성 가능 판정' })).toBeTruthy()
  expect(within(screen.getByRole('table', { name: '확인 항목' })).getAllByRole('row')).toHaveLength(1)
})
