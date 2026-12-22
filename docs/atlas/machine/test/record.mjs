import { execFileSync, spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { constants, tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { runInThisContext } from 'node:vm'
import { gzipSync } from 'node:zlib'

const beside = name => fileURLToPath(new URL(name, import.meta.url))
const [compiler, ...flags] = (process.env.CC ?? 'musl-gcc').split(' ')
const work = mkdtempSync(join(tmpdir(), 'machine-'))
runInThisContext(readFileSync(beside('cases.js'), 'utf8'))
const { cases } = globalThis.G

const build = name => {
  const made = join(work, name)
  execFileSync(compiler, [...flags, '-static', '-O2', '-s', '-o', made, beside(`programs/${name}.c`)], { stdio: 'inherit' })
  return gzipSync(readFileSync(made), { level: 9 }).toString('base64')
}

const answer = ({ args: [name, ...rest], input = '', files = {} }) => {
  for (const [path, content] of Object.entries(files)) writeFileSync(join(work, path), content)
  const { status, signal, stdout, stderr } = spawnSync(join(work, name), rest, { argv0: name, cwd: work, env: {}, input, encoding: 'utf8', maxBuffer: 1 << 26 })
  return { code: signal ? 128 + constants.signals[signal] : status, output: stdout, errors: stderr }
}

const names = [...new Set(cases.map(({ args }) => args[0]))]
const programs = Object.fromEntries(names.map(name => [name, build(name)]))
const answers = cases.map(answer)
rmSync(work, { recursive: true })
writeFileSync(beside('recorded.js'), `(globalThis.G ??= {}).recorded = ${JSON.stringify({ programs, answers }, null, 1)}\n`)
for (const [k, { code, output, errors }] of answers.entries()) console.log(cases[k].args.join(' '), `code ${code}, ${output.length} + ${errors.length} letters`)
