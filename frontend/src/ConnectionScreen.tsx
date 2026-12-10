import { useEffect, useState, type ReactElement } from 'react'
import { fetchConnection, type Connection } from './connection'
import TelegramCard from './TelegramCard'
import TossCard from './TossCard'

type LoadedConnection = { connection: Connection | null; loadError: string | null }

function useConnection(): LoadedConnection {
  const [connection, setConnection] = useState<Connection | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  useEffect(() => {
    fetchConnection().then(setConnection).catch((error: Error) => setLoadError(error.message))
  }, [])
  return { connection, loadError }
}

export default function ConnectionScreen(): ReactElement {
  const { connection, loadError }: LoadedConnection = useConnection()
  return (
    <>
      <h1>연결 설정</h1>
      <p className="sub">처음 로그인하면 본인의 토스증권 키와 텔레그램을 직접 넣습니다. 이 정보는 관리자도 볼 수 없습니다.</p>
      {loadError && <div className="note danger" role="alert">연결 상태를 불러오지 못했습니다. ({loadError})</div>}
      <div className="grid2">
        <div>{connection && <TossCard initialStatus={connection.toss} />}</div>
        <div>
          {connection && <TelegramCard initiallyConnected={connection.telegram.connected} />}
          <PendingCard id="ip" title="이 PC 의 IP" />
        </div>
      </div>
    </>
  )
}

// 뒤의 이슈(#9 IP)가 채울 칸.
function PendingCard({ id, title }: { id: string; title: string }): ReactElement {
  return (
    <section className="card" aria-labelledby={`${id}-title`}>
      <h2 id={`${id}-title`}>{title}</h2>
      <p className="sub">준비 중</p>
    </section>
  )
}
