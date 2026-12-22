import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { compose, mark, stills } from '../tools/still.mjs'

for (const [name, w, theme] of stills) {
  const kept = readFileSync(new URL(`../../img/${name}.svg`, import.meta.url), 'utf8')
  assert.equal(kept.match(/data-of="(\w+)"/)?.[1], mark(compose(w, theme)), `${name}.svg is older than the picture it shows, so run docs/atlas/tools/still.mjs`)
  assert.doesNotMatch(kept, /<text|<image|https?:(?!\/\/www\.w3\.org)|url\(/, `${name}.svg needs a font or a file from elsewhere`)
}
console.log(`${stills.length} still pictures show what the page shows`)
