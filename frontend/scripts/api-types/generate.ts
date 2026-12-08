// 백엔드의 OpenAPI 문서에서 화면용 타입 파일을 만든다.
//   node scripts/api-types/generate.ts write  → src/api-types.gen.ts 를 쓴다
//   node scripts/api-types/generate.ts check  → 지금의 백엔드와 다르면 실패한다
// 서버를 띄우지 않는다. 백엔드의 `krx-trade-scenario openapi` 명령으로 문서를 얻는다.
import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import openapiTS, { astToString } from 'openapi-typescript'

type Mode = 'write' | 'check'

const FRONTEND_DIR: string = fileURLToPath(new URL('../../', import.meta.url))
const BACKEND_DIR: string = fileURLToPath(new URL('../../../backend/', import.meta.url))
const OUTPUT_FILE: string = `${FRONTEND_DIR}src/api-types.gen.ts`
const HEADER: string =
  '// 이 파일은 `npm run gen:api` 가 백엔드의 OpenAPI 문서에서 만든다. 손으로 고치지 않는다.\n\n'

function readOpenApiDocument(): Record<string, unknown> {
  const output: string = execFileSync(
    'uv',
    ['run', '--project', BACKEND_DIR, 'krx-trade-scenario', 'openapi'],
    { encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'] },
  )
  return JSON.parse(output) as Record<string, unknown>
}

async function renderTypes(document: Record<string, unknown>): Promise<string> {
  const ast = await openapiTS(document as Parameters<typeof openapiTS>[0])
  return HEADER + astToString(ast)
}

function readCommittedTypes(): string {
  return existsSync(OUTPUT_FILE) ? readFileSync(OUTPUT_FILE, 'utf8') : ''
}

function parseMode(argument: string | undefined): Mode {
  if (argument === 'write' || argument === 'check') return argument
  throw new Error('사용: node scripts/api-types/generate.ts <write|check>')
}

async function main(): Promise<void> {
  const mode: Mode = parseMode(process.argv[2])
  const rendered: string = await renderTypes(readOpenApiDocument())
  if (mode === 'write') {
    writeFileSync(OUTPUT_FILE, rendered)
    console.log(`만들었다: src/api-types.gen.ts`)
  } else if (rendered !== readCommittedTypes()) {
    console.error('src/api-types.gen.ts 가 지금의 백엔드와 다르다. npm run gen:api 를 돌려 다시 만든다.')
    process.exitCode = 1
  } else {
    console.log('src/api-types.gen.ts 가 지금의 백엔드와 같다.')
  }
}

await main()
