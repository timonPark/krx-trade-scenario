import { useState, type FormEvent, type ReactElement } from 'react'
import { logIn, type LoggedInAccount, type LoginResult } from './auth'
import NoteView from './NoteView'
import { useSubmit, type Note, type Submit } from './submit'

type Props = { onLoggedIn: (account: LoggedInAccount) => void }

export default function LoginScreen({ onLoggedIn }: Props): ReactElement {
  const [loginId, setLoginId] = useState<string>('')
  const [password, setPassword] = useState<string>('')
  const { note, sending, submit }: LoginSubmit = useLoginSubmit(onLoggedIn)

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault()
    void submit(loginId, password)
  }

  return (
    <div className="center">
      <form className="login card" onSubmit={handleSubmit}>
        <LoginFields loginId={loginId} password={password} onLoginId={setLoginId} onPassword={setPassword} />
        <NoteView note={note} />
        <button className="btn primary big" type="submit" disabled={sending}>로그인</button>
        <p className="hint">계정은 관리자가 만들어 줍니다.</p>
      </form>
    </div>
  )
}

type LoginSubmit = { note: Note; sending: boolean; submit: (loginId: string, password: string) => Promise<void> }

// 로그인 요청을 보내고, 거절되면 안내 문구를 남긴다.
function useLoginSubmit(onLoggedIn: (account: LoggedInAccount) => void): LoginSubmit {
  const form: Submit = useSubmit()

  async function submit(loginId: string, password: string): Promise<void> {
    await form.run(async () => {
      const result: LoginResult = await logIn(loginId, password)
      if (result.kind === 'ok') onLoggedIn(result.account)
      else form.refuse(result.message)
    })
  }

  return { note: form.note, sending: form.sending, submit }
}

type FieldsProps = { loginId: string; password: string; onLoginId: (value: string) => void; onPassword: (value: string) => void }

function LoginFields({ loginId, password, onLoginId, onPassword }: FieldsProps): ReactElement {
  return (
    <>
      <div className="logo">krx<span>·</span>trade scenario</div>
      <p className="sub">전략을 쓰고, 승인하면 그대로 실행합니다.</p>
      <label htmlFor="login-id">아이디</label>
      <input id="login-id" type="text" autoComplete="username" value={loginId} onChange={(e) => onLoginId(e.target.value)} />
      <label htmlFor="password">비밀번호</label>
      <input id="password" type="password" autoComplete="current-password" value={password} onChange={(e) => onPassword(e.target.value)} />
    </>
  )
}
