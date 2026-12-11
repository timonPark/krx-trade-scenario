// AI 결과 화면의 A2UI 카탈로그: 기본 배치 컴포넌트와 디자인 시스템 컴포넌트(표, 수치 칸, 제목, 안내 칸).
// 목록 값(표의 행, 수치 칸, 안내 문구)은 데이터 경로로만 받는다. AI 가 값을 직접 쓰면 메시지를 받지 않는다 (TRD 3장 "화면 그리기").
// 서식 함수(formatNumber 등)는 등록하지 않는다: 숫자 서식은 코드가 데이터에 넣는다 (docs/a2ui.md 6절).
import { createElement, type ReactElement } from 'react'
import { z } from 'zod'
import { Catalog, type ComponentApi, type InferredComponentApiSchemaType, type ResolveA2uiProps } from '@a2ui/web_core'
import { A2uiColumn, A2uiList, A2uiRow, A2uiText } from '@a2ui/web_core/catalogs/basic/v1'
import { CommonSchemas } from '@a2ui/web_core/v1_0'
import { createComponentImplementation, type ReactA2uiComponentProps, type ReactCatalogComponent } from '@a2ui/react'
import { Heading, Notice, StatGrid, type StatItem } from '../design'
import Table from '../Table'

export const AI_RESULT_CATALOG_ID: string = 'https://krx-trade-scenario.local/catalogs/ai-result/v1.json'
type PropsOf<Api extends ComponentApi> = ReactA2uiComponentProps<ResolveA2uiProps<InferredComponentApiSchemaType<Api>>>

// 목록 값은 DataBinding(경로만)으로 받는다. DynamicValue 는 직접 쓴 값도 받아 쓰지 않는다.
const TableApi = {
  name: 'Table',
  schema: z.object({ label: z.string(), columns: z.array(z.string()), numeric: z.boolean().optional(), rows: CommonSchemas.DataBinding }),
} satisfies ComponentApi
const StatGridApi = { name: 'StatGrid', schema: z.object({ items: CommonSchemas.DataBinding }) } satisfies ComponentApi
const HeadingApi = { name: 'Heading', schema: z.object({ text: z.string() }) } satisfies ComponentApi
const NoteApi = {
  name: 'Note',
  schema: z.object({ tone: z.enum(['danger', 'warn', 'ok', 'info']), title: z.string(), lines: CommonSchemas.DataBinding }),
} satisfies ComponentApi

// 경로가 가리킨 값의 모양을 확인한다. AI 가 엉뚱한 곳을 가리키면 맞는 항목만 남겨 화면이 깨지지 않게 한다.
const Row: z.ZodType<string[]> = z.array(z.string())
const Stat: z.ZodType<StatItem> = z.object({ label: z.string(), value: z.string(), captionLabel: z.string().optional(), caption: z.string().optional() })

function validItems<T>(value: unknown, item: z.ZodType<T>): T[] {
  if (!Array.isArray(value)) return []
  return value.flatMap((entry: unknown) => {
    const parsed: z.SafeParseReturnType<unknown, T> = item.safeParse(entry)
    return parsed.success ? [parsed.data] : []
  })
}

function renderTable({ props }: PropsOf<typeof TableApi>): ReactElement {
  const rows: string[][] = validItems(props.rows, Row)
  return createElement(Table, { label: props.label, columns: props.columns, numeric: props.numeric ?? true, rows })
}

function renderStatGrid({ props }: PropsOf<typeof StatGridApi>): ReactElement {
  return createElement(StatGrid, { items: validItems(props.items, Stat) })
}

function renderHeading({ props }: PropsOf<typeof HeadingApi>): ReactElement {
  return createElement(Heading, { text: props.text })
}

function renderNote({ props }: PropsOf<typeof NoteApi>): ReactElement {
  return createElement(Notice, { tone: props.tone, title: props.title, lines: validItems(props.lines, z.string()) })
}

export const aiResultCatalog: Catalog<ReactCatalogComponent> = new Catalog(AI_RESULT_CATALOG_ID, '1.0', [
  A2uiText, A2uiRow, A2uiColumn, A2uiList,
  createComponentImplementation(TableApi, renderTable),
  createComponentImplementation(StatGridApi, renderStatGrid),
  createComponentImplementation(HeadingApi, renderHeading),
  createComponentImplementation(NoteApi, renderNote),
])
