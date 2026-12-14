// 디자인 시스템 컴포넌트: 시안(prototype/screens-PROTOTYPE.html)의 디자인 요소. 모양은 index.css 의 같은 이름 클래스가 정한다.
// 고정 데이터 화면은 이것을 React 로 바로 쓰고, AI 결과 화면은 A2UI 카탈로그(a2ui/catalog.ts)로 쓴다 (TRD 3장 "화면 그리기").
import type { ReactElement } from 'react'

export type StatItem = { label: string; value: string; captionLabel?: string; caption?: string }
export type NoteTone = 'danger' | 'warn' | 'ok' | 'info'

// 시안의 .grid4 > .stat: 작은 이름(k) 아래 큰 값(v), 그 아래 흐린 설명.
export function StatGrid({ items }: { items: StatItem[] }): ReactElement {
  return (
    <div className="grid4">
      {items.map((item: StatItem, i: number) => (
        <div key={i} className="stat">
          <div className="k">{item.label}</div>
          <div className="v">{item.value}</div>
          {item.caption && <div className="hint">{item.captionLabel} <span>{item.caption}</span></div>}
        </div>
      ))}
    </div>
  )
}

// 시안의 h2 (카드 안의 절 제목).
export function Heading({ text }: { text: string }): ReactElement {
  return <h2 className="section">{text}</h2>
}

// 시안의 .note: 색으로 성격(위험, 주의, 성공, 안내)을 나타내는 안내 칸.
export function Notice({ tone, title, lines }: { tone: NoteTone; title: string; lines: string[] }): ReactElement {
  return (
    <div className={`note ${tone}`}>
      <div><strong>{title}</strong></div>
      <ul>{lines.map((line: string, i: number) => <li key={i}>{line}</li>)}</ul>
    </div>
  )
}

// 진행 막대: 받을 것 total 개 가운데 done 개를 받았다.
export function ProgressBar({ label, done, total }: { label: string; done: number; total: number }): ReactElement {
  return (
    <div className="progress" role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={total} aria-valuenow={done}>
      <div style={{ width: `${(done / total) * 100}%` }} />
    </div>
  )
}

// 아직 오지 않은 칸의 자리. 칸이 와도 아래 칸이 밀리지 않게 미리 자리를 잡는다.
export function Pending({ label }: { label: string }): ReactElement {
  return <div className="pending" aria-busy="true">{label}</div>
}
