import { createRequire } from 'node:module'
import { createServer } from 'node:http'
import { readFile, readdir } from 'node:fs/promises'
import { extname, join, normalize } from 'node:path'
import { fileURLToPath } from 'node:url'

const { chromium } = createRequire(import.meta.url)('playwright')
const root = fileURLToPath(new URL('../..', import.meta.url))
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.json': 'application/json', '.svg': 'image/svg+xml' }

const inspect = () => {
  const found = []
  const svg = document.querySelector('.fig-draw svg')
  const area = svg.getBoundingClientRect()
  const markup = svg.innerHTML
  const words = document.querySelector('.fig-side').textContent
  for (const bad of ['NaN', 'undefined', 'Infinity', '[object', 'null'])
    if (markup.includes(bad) || words.includes(bad)) found.push(`shows ${bad}`)

  const seen = node => {
    for (let el = node; el && el !== svg; el = el.parentNode) if (Number(el.getAttribute('opacity') ?? 1) < 0.35) return false
    return true
  }
  const texts = [...svg.querySelectorAll('text')].filter(el => el.textContent.trim() && seen(el)).map(el => {
    const box = el.getBoundingClientRect()
    const trim = el.childElementCount ? 2 : box.height * 0.16
    return { el, text: el.textContent.trim().replace(/\s+/g, ' ').slice(0, 40), size: parseFloat(el.getAttribute('font-size')), left: box.left, right: box.right, top: box.top + trim, bottom: box.bottom - trim }
  })
  for (const t of texts) {
    if (t.size < 13) found.push(`text under 13px: "${t.text}" ${t.size}`)
    if (t.left < area.left - 2 || t.right > area.right + 2) found.push(`text leaves the side: "${t.text}" ${Math.round(t.left - area.left)} to ${Math.round(t.right - area.left)} of ${Math.round(area.width)}`)
    if (t.top < area.top - 3 || t.bottom > area.bottom + 3) found.push(`text leaves top or bottom: "${t.text}"`)
  }
  texts.forEach((a, i) => texts.slice(i + 1).forEach(b => {
    const wide = Math.min(a.right, b.right) - Math.max(a.left, b.left)
    const high = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top)
    if (wide > 1.5 && high > 1.5) found.push(`text on text: "${a.text}" and "${b.text}"`)
  }))

  const canvas = document.createElement('canvas').getContext('2d', { willReadFrequently: true })
  const rgb = colour => {
    canvas.clearRect(0, 0, 1, 1)
    canvas.fillStyle = colour
    canvas.fillRect(0, 0, 1, 1)
    const [r, g, b, a] = canvas.getImageData(0, 0, 1, 1).data
    return a > 200 ? [r, g, b] : null
  }
  const light = c => c.map(x => x / 255).map(x => x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4).reduce((all, x, i) => all + x * [0.2126, 0.7152, 0.0722][i], 0)
  const contrast = (a, b) => {
    const [x, y] = [light(a), light(b)].sort((p, q) => q - p)
    return (x + 0.05) / (y + 0.05)
  }
  const under = (x, y, skip) => {
    for (const el of document.elementsFromPoint(x, y)) {
      if (el === skip || skip.contains(el) || el.closest('text')) continue
      const style = getComputedStyle(el)
      const paint = el instanceof SVGGeometryElement ? (el.isPointInFill?.(Object.assign(svg.createSVGPoint(), { x, y }).matrixTransform(el.getScreenCTM().inverse())) && style.fill !== 'none' ? style.fill : style.stroke) : style.backgroundColor
      const colour = paint && paint !== 'none' ? rgb(paint) : null
      if (colour) return colour
    }
    return rgb(getComputedStyle(document.body).backgroundColor)
  }
  for (const t of texts) {
    const y = (t.top + t.bottom) / 2
    const halo = t.el.hasAttribute('data-halo')
    const at = [t.left + 1, (t.left + t.right) / 2, t.right - 1].map(x => under(x, y, t.el))
    if (!halo && at.some(c => contrast(c, at[1]) > 1.15)) found.push(`text crosses an edge: "${t.text}"`)
    const ink = rgb(getComputedStyle(t.el).fill)
    const back = halo ? rgb(getComputedStyle(t.el).stroke) : at[1]
    const need = t.size >= 24 || (t.size >= 18.5 && Number(t.el.getAttribute('font-weight')) >= 700) ? 3 : 4.5
    if (ink && back && contrast(ink, back) < need) found.push(`contrast ${contrast(ink, back).toFixed(1)}: "${t.text}"`)
  }

  for (const el of svg.querySelectorAll('[data-tap],[data-grab]')) {
    const box = el.getBoundingClientRect()
    if (box.width < 24 || box.height < 24) found.push(`small target ${Math.round(box.width)}x${Math.round(box.height)}: ${el.dataset.tap ?? el.dataset.grab}`)
    if (!el.getAttribute('aria-label')) found.push(`target without a name: ${el.dataset.tap ?? el.dataset.grab}`)
    if (el.dataset.grab) {
      const top = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2)
      if (top && !el.contains(top)) found.push(`covered handle: ${el.dataset.grab}`)
    }
  }

  const said = document.querySelector('.say').textContent
  if (!said.trim()) found.push('says nothing')
  if (said.length > 240) found.push(`says too much: ${said.length} letters`)
  if (/[\u2014\u2192]| - /.test(said)) found.push('dash or arrow in the sentence')
  if (document.documentElement.scrollWidth > innerWidth + 1) found.push(`page scrolls sideways: ${document.documentElement.scrollWidth}`)
  if (area.height > 820) found.push(`taller than a screen: ${Math.round(area.height)}`)
  return found
}

const between = id => {
  const spec = G.figures[id], found = []
  const width = document.querySelector('.fig-draw').clientWidth
  const start = { ...spec.state }
  for (const { name, set } of spec.tries ?? []) {
    const now = { ...start, ...set }
    const v = { w: width, narrow: width < 560, wide: width >= 900, now, id }
    for (const t of [0.13, 0.5, 0.87]) {
      const { body } = spec.draw(G.mix(start, now, t), v)
      if (/NaN|undefined|Infinity/.test(String(G.h`${body}`))) found.push(`breaks on the way to "${name}"`)
    }
  }
  return found
}

const targets = '.fig-side button:not(:disabled), .fig-draw [data-tap]'
const press = i => {
  const all = [...document.querySelectorAll('.fig-side button:not(:disabled), .fig-draw [data-tap]')]
  const el = all[i % all.length]
  el?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  return el ? (el.textContent.trim() || el.getAttribute('aria-label') || el.dataset.tap || '').slice(0, 30) : ''
}
const slide = part => {
  for (const input of document.querySelectorAll('.fig-side input[data-key]')) {
    input.value = Number(input.min) + (Number(input.max) - Number(input.min)) * part
    input.dispatchEvent(new Event('input', { bubbles: true }))
  }
}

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

const asked = process.argv.slice(2)
const ids = asked.length ? asked : (await readdir(join(root, 'atlas/figures'))).filter(name => name.endsWith('.js')).map(name => name.slice(0, -3)).sort()
const server = await serve()
const browser = await chromium.launch()
let failures = 0

for (const id of ids) {
  const issues = new Map()
  const note = (where, list) => {
    for (const text of list) issues.set(text, issues.get(text) ?? where)
  }
  for (const theme of ['light', 'dark'])
    for (const width of [360, 720, 1180]) {
      const page = await browser.newPage({ viewport: { width: width + 40, height: 1700 }, reducedMotion: 'reduce', colorScheme: theme })
      const where = text => `${width}px ${theme}${text ? `, ${text}` : ''}`
      page.on('pageerror', error => note(where('running'), [`error: ${error.message}`]))
      page.on('console', message => message.type() === 'error' && note(where('running'), [`console: ${message.text()}`]))
      await page.goto(`http://127.0.0.1:${server.address().port}/atlas/test/bench.html?figure=${id}`)
      const ready = await page.evaluate(() => G.ready.then(() => true, error => error.message))
      if (ready !== true) {
        note(where(), [`does not start: ${ready}`])
        await page.close()
        continue
      }
      await page.waitForTimeout(60)
      const check = async text => note(where(text), await page.evaluate(inspect))
      await check('at the start')
      note(where(), await page.evaluate(between, id))
      const count = await page.locator(targets).count()
      if (theme === 'light') {
        for (let i = 0; i < count; i++) {
          await page.evaluate(id => G.bench.go({ set: { ...G.figures[id].state }, ms: 0 }), id)
          await check(`after "${await page.evaluate(press, i)}"`)
        }
        for (const part of [0, 0.21, 0.5, 0.79, 1]) {
          await page.evaluate(slide, part)
          await check(`slider at ${part}`)
        }
        let seed = 7
        const walk = []
        for (let i = 0; i < 24; i++) {
          seed = seed * 48271 % 2147483647
          walk.push(await page.evaluate(press, seed))
          await check(`after ${walk.slice(-4).map(name => `"${name}"`).join(', ')}`)
        }
      }
      await page.close()
    }
  if (issues.size) failures++
  console.log(`${issues.size ? '✗' : '✓'} ${id}`)
  for (const [text, where] of issues) console.log(`    ${text}   (${where})`)
}

await browser.close()
server.close()
process.exitCode = failures ? 1 : 0
