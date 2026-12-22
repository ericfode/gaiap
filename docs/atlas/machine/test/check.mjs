import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { extname, join, normalize } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const { chromium } = createRequire(import.meta.url)('playwright')
const root = fileURLToPath(new URL('../../..', import.meta.url))
const folder = 'atlas/machine/'
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm' }

const serve = () => new Promise(done => {
  const server = createServer(async (request, response) => {
    const path = join(root, normalize(new URL(request.url, 'http://x').pathname))
    try {
      const body = await readFile(path)
      response.writeHead(200, { 'content-type': kinds[extname(path)] ?? 'application/octet-stream' }).end(body)
    } catch {
      response.writeHead(404).end()
    }
  }).listen(0, '127.0.0.1', () => done(server))
})

const policy = host => `default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' blob: data: ${host}; worker-src blob:; connect-src ${host}`
const quoted = text => text.replaceAll('&', '&amp;').replaceAll('"', '&quot;')
const caged = host => {
  const scripts = ['test/cases.js', 'test/recorded.js', 'machine.js', 'test/page.js'].map(name => `<script src="${host}/${folder}${name}"></script>`)
  const inside = `<meta http-equiv="Content-Security-Policy" content="${quoted(policy(host))}"><table><tbody></tbody></table>${scripts.join('')}`
  return `<iframe sandbox="allow-scripts" srcdoc="${quoted(inside)}"></iframe>`
}

const server = process.argv[2] ? undefined : await serve()
const host = process.argv[2] ?? `http://127.0.0.1:${server.address().port}`
const visit = url => async page => {
  await page.goto(url)
  return page.mainFrame()
}
const places = {
  'from a file': visit(pathToFileURL(join(root, folder, 'test/index.html')).href),
  'from a server': visit(`${host}/${folder}test/index.html`),
  'in a sandboxed frame': async page => {
    await page.setContent(caged(host))
    return page.frames()[1]
  },
}
const ways = {
  'in a worker': async () => {},
  'on the page thread': page => page.addInitScript(() => { delete globalThis.Worker }),
  'with the core embedded': page => page.addInitScript({ path: join(root, folder, 'core.js') }),
}

const browser = await chromium.launch()
let failures = 0
for (const [place, enter] of Object.entries(places))
  for (const [way, prepare] of Object.entries(ways)) {
    const page = await browser.newPage()
    const issues = [], asked = []
    page.on('pageerror', error => issues.push(error.message))
    page.on('console', message => message.type() === 'error' && issues.push(message.text()))
    page.on('request', request => asked.push(request.url()))
    await prepare(page)
    const frame = await enter(page)
    await frame.waitForFunction(() => globalThis.G?.trials)
    const done = await frame.evaluate(() => G.trials)
    const workers = page.workers().length
    if (workers !== (way === 'on the page thread' ? 0 : 1)) issues.push(`${workers} workers`)
    for (const { args, differs } of done) if (differs.length) issues.push(`${args.join(' ')} differs in ${differs.join(' and ')}`)
    const core = asked.map(url => url.split('/').at(-1)).filter(name => name.startsWith('core.')).join(', ') || 'nothing'
    if (issues.length) failures++
    console.log(`${issues.length ? '✗' : '✓'} ${place}, ${way}: ${done.length} programs, ${Math.round(done.reduce((sum, { ms }) => sum + ms, 0))} ms, asked for ${core}`)
    for (const issue of issues) console.log(`    ${issue}`)
    await page.close()
  }

await browser.close()
server?.close()
process.exitCode = failures ? 1 : 0
