import assert from 'node:assert/strict'
import { writeFile } from 'node:fs/promises'
import { open } from './browser.mjs'

const file = new URL('../../film/source/kept.js', import.meta.url), keep = process.argv[2] === 'keep'
if (keep) await writeFile(file, 'export const kept = []\n')

const { browser, base, close } = await open()
const page = await browser.newPage()
await page.goto(`${base}/film/words.js`)
const seen = await page.evaluate(async keep => {
  const { openFilm } = await import('/film/source/film.js')
  const { alike, glance, strayed, times } = await import('/film/source/likeness.js')
  const film = await openFilm(document.createElement('canvas'), { width: 320, height: 180 })
  return keep
    ? times.map(t => [t, btoa(String.fromCharCode(...glance(film, t, 16)))])
    : { times, alike: alike(film), most: [1, 4, 8].map(samples => strayed(film, samples)) }
}, keep)
await close()

if (keep) await writeFile(file, `export const kept = [\n${seen.map(([t, text]) => `  [${t}, '${text}'],\n`).join('')}]\n`)
else {
  assert.deepEqual(seen.most[0].map(([t]) => t), seen.times)
  assert.ok(seen.alike, `the film has changed: ${JSON.stringify(seen.most)}, keep a new likeness`)
  console.log(`the live film looks like the kept one: ${seen.most.map(list => list.map(([t, by]) => `${t} s off by ${by}`).join(', ')).join(' | ')}`)
}
