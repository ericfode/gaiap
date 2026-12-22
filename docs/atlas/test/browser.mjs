import { createRequire } from 'node:module'
import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { extname, join, normalize } from 'node:path'
import { fileURLToPath } from 'node:url'

const { chromium } = createRequire(import.meta.url)('playwright')
const root = fileURLToPath(new URL('../..', import.meta.url))
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.json': 'application/json', '.svg': 'image/svg+xml' }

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

export const open = async () => {
  const server = await serve(), browser = await chromium.launch()
  return {
    browser,
    base: `http://127.0.0.1:${server.address().port}`,
    close: async () => {
      await browser.close()
      server.close()
    },
  }
}
