import { useEffect, useState, type ReactElement } from 'react'
import { fetchConnection, type Connection } from './connection'
import TelegramCard from './TelegramCard'
import TossCard from './TossCard'
import IpCard from './IpCard'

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
      {connection && <ConnectionCards connection={connection} />}
    </>
  )
}

// 토스 칸에서 키를 저장하면 IP 칸이 새로 고치지 않아도 확인 버튼을 보여 준다.
function ConnectionCards({ connection }: { connection: Connection }): ReactElement {
  const [tossConnected, setTossConnected] = useState<boolean>(connection.toss.connected)
  return (
    <div className="grid2">
      <div><TossCard initialStatus={connection.toss} onConnected={() => setTossConnected(true)} /></div>
      <div>
        <TelegramCard initiallyConnected={connection.telegram.connected} />
        <IpCard initialStatus={connection.ip} tossConnected={tossConnected} />
      </div>
    </div>
  )
}
