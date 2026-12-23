import assert from 'node:assert/strict'
import { open } from './browser.mjs'

const { browser, base, close } = await open()
const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, reducedMotion: 'reduce' }), errors = []
page.on('pageerror', error => errors.push(error.message))
await page.route('**/film.mp4', route => route.fulfill({ status: 404 }))
await page.goto(`${base}/index.html#film`)
await page.waitForFunction(() => 'ready' in document.documentElement.dataset)

const look = () => page.evaluate(() => {
  const box = document.querySelector('.film')
  return {
    plate: !box.querySelector('.play').hidden && box.querySelector('.play span').textContent,
    desk: !box.querySelector('.desk').hidden,
    words: box.nextElementSibling.open && box.nextElementSibling.querySelector('p').textContent.length > 600,
    focus: document.activeElement.textContent,
  }
})
for (const press of ['first', 'second']) {
  await page.locator('.play').click()
  await page.waitForFunction(() => document.querySelector('.spoken').open && !document.querySelector('.play').hidden)
  assert.deepEqual(await look(), { plate: 'The film did not load here. What it says is written below.', desk: false, words: true, focus: 'Read what the film says' }, `${press} press`)
  await page.locator('.spoken summary').click()
}
assert.deepEqual(errors, [])
console.log('Without its file the film says so and shows its words')
await close()
