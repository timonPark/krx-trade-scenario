// 보내기 버튼이 있는 화면이 함께 쓰는 상태: 보내는 중, 안내(성공·실패) 문구.
import { useState } from 'react'

export const SAVED_PLACEHOLDER: string = '저장됨 · 다시 볼 수 없고 교체만 됩니다'
export type Note = { kind: 'ok' | 'danger'; text: string } | null
export type Submit = {
  note: Note
  sending: boolean
  run: (work: () => Promise<void>) => Promise<void>
  refuse: (text: string) => void
  ok: (text: string) => void
  clear: () => void
}

type Notes = Pick<Submit, 'note' | 'refuse' | 'ok' | 'clear'>
type Sending = Pick<Submit, 'sending' | 'run'>

function useNotes(): Notes {
  const [note, setNote] = useState<Note>(null)
  function refuse(text: string): void {
    setNote({ kind: 'danger', text })
  }
  function ok(text: string): void {
    setNote({ kind: 'ok', text })
  }
  function clear(): void {
    setNote(null)
  }
  return { note, refuse, ok, clear }
}

// 작업이 끝날 때까지 버튼을 막는다. 작업이 예외로 끝나도 막힌 채 남지 않고, 예외는 삼킨다.
function useSending(): Sending {
  const [sending, setSending] = useState<boolean>(false)
  async function run(work: () => Promise<void>): Promise<void> {
    setSending(true)
    try {
      await work()
    } catch {
      // 문구는 바꾸지 않는다. 사용자는 다시 누를 수 있다.
    } finally {
      setSending(false)
    }
  }
  return { sending, run }
}

export function useSubmit(): Submit {
  return { ...useNotes(), ...useSending() }
}
