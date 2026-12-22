import assert from 'node:assert/strict'
import { open } from './browser.mjs'

const { browser, base, close } = await open()
const wait = ms => new Promise(done => setTimeout(done, ms))

const swipes = async (ignoring, tries) => {
  const context = await browser.newContext({ viewport: { width: 390, height: 760 }, hasTouch: true, isMobile: true, reducedMotion: 'reduce', deviceScaleFactor: 1 })
  const page = await context.newPage(), finger = await context.newCDPSession(page)
  const touch = (type, ...touchPoints) => finger.send('Input.dispatchTouchEvent', { type, touchPoints })
  await page.goto(`${base}/index.html`)
  if (ignoring) await page.addStyleTag({ content: '* { touch-action: auto !important }' })
  await page.evaluate(() => document.addEventListener('pointercancel', () => window.lost = true, true))
  for (const [id, grab, dx, dy, held] of tries) {
    await page.evaluate(id => { location.hash = id }, id)
    const knob = page.locator(`.fig-draw [data-grab="${grab}"]`).first()
    await knob.evaluate(node => node.scrollIntoView({ block: 'center' }))
    await wait(100)
    const { x, y, width, height } = await knob.boundingBox(), from = { x: x + width / 2, y: y + height / 2 }
    const look = () => page.evaluate(() => ({ picture: document.querySelector('.fig-draw svg').innerHTML, lost: !!window.lost }))
    await page.evaluate(() => { window.lost = false })
    const before = await look()
    await touch('touchStart', from)
    for (let i = 1; i <= 8; i++) {
      await touch('touchMove', { x: from.x + dx * i / 8, y: from.y + dy * i / 8 })
      await wait(16)
    }
    const during = await look()
    await touch('touchEnd')
    assert.deepEqual({ id, moved: during.picture !== before.picture, lost: during.lost }, { id, moved: held, lost: !held })
  }
  await context.close()
}

const tries = [
  ['baseline', 'line', 3, 60, true],
  ['clocks', 'ends', 3, 60, true],
  ['siding', 'slip:short', 60, 3, true],
  ['stock', 'count', -60, 4, true],
  ['trust', 'gap', 90, 4, true],
  ['stock', 'count', 3, -70, false],
]
await Promise.all([swipes(false, tries), swipes(true, tries)])
await close()
console.log(`${tries.length} swipes on a phone, with and without touch-action: knobs follow the finger, the page scrolls past level ones`)
