import { useState, type ReactElement } from 'react'
import type { LoggedInAccount } from './auth'
import ConnectionScreen from './ConnectionScreen'
import { menuFor, roleLabel, type MenuItem, type PageKey } from './menu'
import StockDataCard from './StockDataCard'
import StrategyRequestCard from './StrategyRequestCard'

type Props = { account: LoggedInAccount; logOutError: string | null; onLogOut: () => void }

export default function AppShell({ account, logOutError, onLogOut }: Props): ReactElement {
  const menu: MenuItem[] = menuFor(account.role)
  const [current, setCurrent] = useState<PageKey>(menu[0].key)
  const page: MenuItem = menu.find((item) => item.key === current) ?? menu[0]

  return (
    <div className="app">
      <SideMenu account={account} menu={menu} current={current} onSelect={setCurrent} onLogOut={onLogOut} />
      <section className="page">
        {logOutError && <div className="note danger" role="alert">로그아웃하지 못했습니다. ({logOutError})</div>}
        <PageBody page={page} />
      </section>
    </div>
  )
}

function PageBody({ page }: { page: MenuItem }): ReactElement {
  if (page.key === 'connection') return <ConnectionScreen />
  if (page.key === 'strategies') return <><h1>전략</h1><StrategyRequestCard /><StockDataCard /></>
  return (
    <>
      <h1>{page.label}</h1>
      <p className="sub">준비 중</p>
    </>
  )
}

type SideMenuProps = { account: LoggedInAccount; menu: MenuItem[]; current: PageKey; onSelect: (key: PageKey) => void; onLogOut: () => void }

function SideMenu({ account, menu, current, onSelect, onLogOut }: SideMenuProps): ReactElement {
  return (
    <aside className="side">
      <div className="logo">krx<span>·</span>trade</div>
      {menu.map((item) => (
        <button key={item.key} className={item.key === current ? 'nav active' : 'nav'} onClick={() => onSelect(item.key)}>
          {item.label}
        </button>
      ))}
      <div className="me">
        <strong>{account.login_id}</strong>
        <br />
        <span className="sub">{roleLabel(account.role)}</span>
        <br />
        <button className="link" onClick={onLogOut}>로그아웃</button>
      </div>
    </aside>
  )
}
