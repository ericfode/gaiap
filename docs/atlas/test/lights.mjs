import assert from 'node:assert/strict'
import { open } from './browser.mjs'

const { browser, base, close } = await open()
const page = await browser.newPage(), strengths = [0, 0.1, 0.5, 1, 4, 16, 64, 1000]
await page.goto(`${base}/film/words.js`)
const shown = await page.evaluate(async strengths => {
  const { makePainter } = await import('/film/source/painter.js')
  const letters = Object.assign(document.createElement('canvas'), { width: 1, height: 1 })
  const painter = await makePainter(document.createElement('canvas'), letters), size = 32
  painter.fit(size, size)
  return strengths.map(light => {
    painter.start()
    painter.view({ eye: [0, 0, 0] }, {}, [light, light, light])
    painter.collect(1)
    painter.finish(0, 1)
    const seen = painter.pixels(new Uint8Array(size * size * 4)).filter((_, i) => i % 4 < 3)
    return { light, darkest: Math.min(...seen) }
  })
}, strengths)
await close()

shown.reduce((last, now) => {
  assert.ok(now.darkest >= last.darkest, `light ${now.light} shows as ${now.darkest}, light ${last.light} as ${last.darkest}`)
  return now
})
assert.ok(shown.at(-1).darkest > 250)
console.log(shown.map(({ light, darkest }) => `${light}: ${darkest}`).join('  '))
