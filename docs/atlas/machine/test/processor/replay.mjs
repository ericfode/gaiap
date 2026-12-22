import { readFileSync } from 'node:fs'

const ROOM = 144
const SAMPLE = ROOM + 72
const NUMBERS = 8192
const escaped = {}
let m
const view = (at, size) => new Uint8Array(m.memory.buffer, at >>> 0, size)
const host = {
  escape: () => { throw escaped },
  emit: () => {},
  clock: kind => kind,
  scatter: (at, size) => { view(at, size).fill(7) },
}
const { instance } = await WebAssembly.instantiate(readFileSync(process.argv[2]), { host })
m = instance.exports
m.set_up()
const STATE = m.state_size(), top = m.__stack_pointer.value

const inbox = process.stdin[Symbol.asyncIterator]()
let held = Buffer.alloc(0)
const take = async size => {
  const parts = [held]
  for (let have = held.length; have < size;) {
    const { value, done } = await inbox.next()
    if (done) return
    parts.push(value)
    have += value.length
  }
  held = parts.length > 1 ? Buffer.concat(parts) : held
  const taken = held.subarray(0, size)
  held = held.subarray(size)
  return taken
}

const play = () => {
  try {
    m.play()
  } catch (thrown) {
    m.__stack_pointer.value = top
    if (thrown !== escaped) return thrown.message
  }
  return m.look() ? undefined : play()
}

const nameOf = sample => String.fromCharCode(...sample.subarray(ROOM + 8, sample.indexOf(0, ROOM + 8)))
let count = 0
const wrong = new Map()
for (let sample; (sample = await take(SAMPLE)); count++) {
  view(m.sample(), SAMPLE).set(sample)
  if (sample.readUInt32LE(ROOM + 4)) view(m.before() + STATE, NUMBERS).set(await take(NUMBERS))
  view(m.before(), STATE).set(await take(STATE))
  const expected = Buffer.from(await take(STATE)), changed = (await take(4)).readUInt32LE(0)
  const figures = changed ? await take(NUMBERS) : view(m.before() + STATE, NUMBERS)
  const broken = play()
  const same = !broken && !Buffer.compare(expected, view(m.ours(), STATE)) && !Buffer.compare(figures, view(m.ours() + STATE, NUMBERS))
  if (!same) wrong.set(nameOf(sample), (wrong.get(nameOf(sample)) ?? 0) + 1)
}
for (const [name, times] of wrong) console.log(`${name}: ${times}`)
console.log(`${count} samples played in WebAssembly, ${[...wrong.values()].reduce((a, b) => a + b, 0)} differ from the native build`)
process.exitCode = wrong.size ? 1 : 0
