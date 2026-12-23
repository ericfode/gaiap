import { readFileSync, writeFileSync } from 'node:fs'
import { gzipSync } from 'node:zlib'

const beside = name => new URL(name, import.meta.url)
const [from = beside('core.wasm'), to = beside('core.js'), name = 'machineCore'] = process.argv.slice(2)
const packed = gzipSync(readFileSync(from), { level: 9 })
packed[9] = 255
writeFileSync(to, `(globalThis.G ??= {}).${name} = '${packed.toString('base64')}'\n`)
console.log(`${name}: ${packed.length} bytes packed`)
