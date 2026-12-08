import { useEffect, useState, type ReactElement } from 'react'
import AppShell from './AppShell'
import LoginScreen from './LoginScreen'
import { fetchMe, logOut, type LoggedInAccount } from './auth'

type AuthState =
  | { kind: 'checking' }
  | { kind: 'out' }
  | { kind: 'in'; account: LoggedInAccount; logOutError: string | null }
  | { kind: 'error'; message: string }

export default function App(): ReactElement {
  const [auth, setAuth] = useState<AuthState>({ kind: 'checking' })

  useEffect(() => {
    fetchMe()
      .then((account) => setAuth(account ? { kind: 'in', account, logOutError: null } : { kind: 'out' }))
      .catch((error: Error) => setAuth({ kind: 'error', message: error.message }))
  }, [])

  function handleLogOut(account: LoggedInAccount): void {
    logOut()
      .then(() => setAuth({ kind: 'out' }))
      .catch((error: Error) => setAuth({ kind: 'in', account, logOutError: error.message }))
  }

  return renderScreen(auth, setAuth, handleLogOut)
}

function renderScreen(auth: AuthState, setAuth: (state: AuthState) => void, onLogOut: (account: LoggedInAccount) => void): ReactElement {
  if (auth.kind === 'checking') return <p className="center">확인하고 있습니다…</p>
  if (auth.kind === 'error') return <p className="center" role="alert">서버에 연결하지 못했습니다. ({auth.message})</p>
  if (auth.kind === 'out') return <LoginScreen onLoggedIn={(account) => setAuth({ kind: 'in', account, logOutError: null })} />
  return <AppShell account={auth.account} logOutError={auth.logOutError} onLogOut={() => onLogOut(auth.account)} />
}
