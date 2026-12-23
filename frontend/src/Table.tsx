// 디자인 시스템의 표 (시안의 table). AI 결과 화면의 A2UI 카탈로그에도 등록한다: A2UI 기본 컴포넌트에 표가 없다 (docs/a2ui.md 4절).
import type { ReactElement } from 'react'

// numeric 이면 첫 칸 밖의 칸을 숫자로 보고 오른쪽에 맞춘다. 머리글이 없으면 thead 를 그리지 않는다.
export type TableProps = { label: string; columns: readonly string[]; rows: string[][]; numeric?: boolean }

export default function Table({ label, columns, rows, numeric = true }: TableProps): ReactElement {
  const align = (i: number): string | undefined => (numeric && i > 0 ? 'num' : undefined)
  return (
    <div className="tbl">
      <table aria-label={label}>
        {columns.length > 0 && <thead><tr>{columns.map((name: string, i: number) => <th key={i} className={align(i)}>{name}</th>)}</tr></thead>}
        <tbody>
          {rows.map((cells: string[], r: number) => (
            <tr key={r}>{cells.map((cell: string, i: number) => <td key={i} className={align(i)}>{cell}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
