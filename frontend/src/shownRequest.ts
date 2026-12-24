// 화면에 보이는 전략 요청 하나: 열 때 가장 최근 요청을 읽고, 판정이 끝날 때까지 다시 읽는다.
import { useEffect, useState } from 'react'
import type { Result } from './api'
import { isUnfinished, readLatestRequest, readRequest, type StrategyRequest } from './strategyRequest'

const READ_AGAIN_MILLISECONDS: number = 2000
type SetRequest = (change: (shown: StrategyRequest | null) => StrategyRequest | null) => void
type SetProblem = (problem: string | null) => void
export type ShownRequest = Readonly<{ request: StrategyRequest | null; problem: string | null; show: (request: StrategyRequest) => void }>

// 읽는 사이 새로 요청했으면 그 요청이 더 새것이므로 그대로 둔다.
function useLatestRequest(setRequest: SetRequest, setProblem: SetProblem): void {
  useEffect(() => {
    void readLatestRequest().then((answer: Result<StrategyRequest | null>): void => {
      if (answer.kind === 'refused') setProblem(`가장 최근 요청을 읽지 못했습니다. 화면을 다시 열어 주세요 (${answer.message})`)
      else setRequest((shown: StrategyRequest | null): StrategyRequest | null => shown ?? answer.body)
    })
  }, [setRequest, setProblem])
}

// 앞의 답이 온 뒤에 다음을 기다려, 서버가 느려도 요청이 쌓이지 않는다. 읽지 못해도 계속 읽는다.
function useReadingAgain(id: number | null, setRequest: SetRequest, setProblem: SetProblem): void {
  const [tries, setTries] = useState<number>(0)
  useEffect(() => {
    if (id === null) return
    let stopped: boolean = false
    async function readAgain(unfinishedId: number): Promise<void> {
      const answer: Result<StrategyRequest> = await readRequest(unfinishedId)
      if (stopped) return
      if (answer.kind === 'ok') setRequest((): StrategyRequest => answer.body)
      setProblem(answer.kind === 'ok' ? null : `판정 상태를 읽지 못했습니다. 2초마다 다시 읽습니다 (${answer.message})`)
      setTries((count: number): number => count + 1)
    }
    const timer: ReturnType<typeof setTimeout> = setTimeout(() => void readAgain(id), READ_AGAIN_MILLISECONDS)
    return (): void => { stopped = true; clearTimeout(timer) }
  }, [id, tries, setRequest, setProblem])
}

export function useShownRequest(): ShownRequest {
  const [request, setRequest] = useState<StrategyRequest | null>(null)
  const [latestProblem, setLatestProblem] = useState<string | null>(null)
  const [problem, setProblem] = useState<string | null>(null)
  useLatestRequest(setRequest, setLatestProblem)
  useReadingAgain(request !== null && isUnfinished(request) ? request.id : null, setRequest, setProblem)

  function show(asked: StrategyRequest): void {
    setProblem(null)
    setRequest(asked)
  }

  // 최근 요청을 읽지 못한 것은 보이는 요청이 없을 때만 뜻이 있다.
  return { request, problem: request === null ? latestProblem : problem, show }
}
