// 보내기 결과의 안내 문구. 실패는 alert, 성공은 status 로 읽힌다.
import type { ReactElement } from 'react'
import type { Note } from './submit'

export default function NoteView({ note }: { note: Note }): ReactElement | null {
  if (note === null) return null
  return <div className={`note ${note.kind}`} role={note.kind === 'danger' ? 'alert' : 'status'}>{note.text}</div>
}
