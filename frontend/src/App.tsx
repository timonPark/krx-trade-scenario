import { useEffect, useState } from 'react'
import { getHealth, type Health } from './api'

type ServerState = { kind: 'loading' } | { kind: 'ok'; health: Health } | { kind: 'error'; message: string }

export default function App() {
  const [server, setServer] = useState<ServerState>({ kind: 'loading' })

  useEffect(() => {
    getHealth()
      .then((health) => setServer({ kind: 'ok', health }))
      .catch((error: Error) => setServer({ kind: 'error', message: error.message }))
  }, [])

  return (
    <main>
      <h1>krx·trade scenario</h1>
      {server.kind === 'loading' && <p>서버를 확인하고 있습니다…</p>}
      {server.kind === 'ok' && (
        <p>서버에 연결되었습니다. {server.health.dry_run ? '시험 모드입니다. 주문은 나가지 않습니다.' : '실제 주문 모드입니다.'}</p>
      )}
      {server.kind === 'error' && <p role="alert">서버에 연결하지 못했습니다. ({server.message})</p>}
    </main>
  )
}
