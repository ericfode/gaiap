import { length, says } from './clock.js'
import { faction, station } from './faction.js'
import { back, gone, jobs, more, planned, resultOf, till, totals, water, week } from './ledger.js'
import { count, each, kinds, lights } from './crowd.js'
import { loose, resting, riding, whereIs } from './journey.js'
import { bases, cell, pillars, pillarSlot } from './towers.js'
import { bars, report } from './page.js'
import { done, levelOf, lift, payment, rise, unknown } from './row.js'
import { added, counted, flights, landings } from './plan.js'
import { parts } from './jobs.js'
import { held, totalAt } from './total.js'
import { drawHelps, helps } from './helps.js'
import { beads, drawWater } from './water.js'
import { drawLabels } from './labels.js'
import { built, purse } from './wheel.js'
import { drawPair, grown, solidAt } from './pair.js'
import { moodAt } from './mood.js'
import { drawPlatform } from './platform.js'
import { drawLegend } from './legend.js'
import { drawBalance } from './balance.js'
import { drawRoute } from './route.js'
import { scenes } from './scenes.js'
import { lens, place } from './camera.js'
import { poseAt } from './path.js'
import { night } from './tone.js'
import { abs, acos, ceil, cos, dot, floor, hypot, log, max, min, PI, range, round, scale, sin, sub, sum, tan } from './math.js'

let wrong = 0
const say = (fine, text) => {
  if (!fine) wrong++
  console.log(`${fine ? 'ok   ' : 'WRONG'} ${text}`)
}
const same = (name, a, b) => say(a === b, `${name}: ${a / 100} and ${b / 100}`)

const checkStation = () => {
  say(till.cameIn === station.guests * station.price, `${station.guests} guests at ${station.price} is ${till.cameIn}`)
  say(till.used === station.units * station.cost, `${station.units} units at ${station.cost} is ${till.used}, so ${till.earned} earned`)
  say(till.needed === station.units * station.tomorrow, `${station.units} units at ${station.tomorrow} is ${till.needed}, so ${till.short} short`)
}

const checkFaction = () => {
  same('came in', totals.cameIn, 81218545)
  same('still here', totals.stillHere, 35315000)
  same('gone', totals.gone, 45903545)
  same('came in, still here plus gone', totals.cameIn, totals.stillHere + totals.gone)
  same('came in, and the lines that carry it', totals.cameIn, sum(kinds.filter(kind => !kind.side), kind => kind.amount))
  same('gone, and the lines that carry it', totals.gone, sum(kinds.filter(kind => kind.fate), kind => kind.amount))
  say(back.more > gone.more && back.less < gone.less, `more is ${back.more / 100} for ${gone.more / 100}, less is ${back.less / 100} for ${gone.less / 100}`)
}

const checkPage = () => {
  const row = Object.fromEntries(report.map(({ name, centi }) => [name, centi]))
  same('the page balances', row['Came in'], row['Still here'] + row.Gone)
  Object.entries(bars).forEach(([name, list]) => same(`the bar of ${name}`, row[name], sum(list, ([, centi]) => centi)))
}

const results = {
  Exchange: 8408200, Guests: 3661700, Freight: 2130600, Salvage: 1047800, 'No job': 0,
  Vega: -300000, 'Deep ice': -1371300, Guard: -2490000, 'Outer run': -7514200,
}
const checkJobs = () => {
  Object.entries(results).forEach(([name, centi]) => same(name, resultOf(name), centi))
  say(jobs.length === 9 && jobs.every(({ result }, i) => !i || result <= jobs[i - 1].result), `${jobs.length} jobs, from the best to the worst`)
  same('nine jobs, less what nobody can explain', sum(jobs, ({ result }) => result) - faction.unknown, 3451000)
  say([...jobs.map(({ result }) => result), faction.unknown].every(centi => centi % 100 === 0), 'every job and what nobody can explain are whole credits, so what is written adds up')
  same('the same from the books', week, back.more + back.less - gone.more - gone.less - gone.lost - gone.unknown)
  jobs.forEach(({ name, result }) => same(`${name} stands or hangs at 95 s`, levelOf(name, 95), result))
}

const checkSlab = () => {
  const { from, to, units, price, worth } = water
  same(`${units} water at ${price / 100}`, worth, 2394000)
  say(payment.length === 2 && payment.every(({ by }) => abs(by) === worth) && !sum(payment, ({ by }) => by), 'the slab leaves one job and reaches one other, and adds nothing')
  const held = t => sum(parts(t).filter(({ name, tone }) => [from, to].includes(name) && tone !== night.short), ({ low, high }) => high - low) / rise
  const times = range(335).map(n => 96.4 + n / 100), offs = times.map(t => abs(held(t) - resultOf(to)) / 100), off = max(...offs)
  say(off < 1, `what ${to} had stays as large as it was all the way, off by at most ${off.toFixed(2)}, at ${times[offs.indexOf(off)].toFixed(2)} s`)
  same(`${from} with its water paid`, levelOf(from, 101), 1022700)
  same(`${to} with its water paid`, levelOf(to, 101), 1267700)
  same('both together, before and after', levelOf(from, 95) + levelOf(to, 95), levelOf(from, 101) + levelOf(to, 101))
}

const totalsShown = [[89.2, 0], [91.95, 15248300], [93.3, 3572800], [94, 3451000], [101, 3451000], [104.8, 11265200], [107.7, 14937200]]
const checkTotal = () => {
  totalsShown.forEach(([t, centi]) => same(`the total at ${t} s`, totalAt(t), centi))
  const frames = range(18.9 * 60).map(n => 89.1 + n / 60), lifting = t => t > lift.from && t < 100
  const owed = ({ high, tone }) => high <= 0 && [night.short, night.soft].includes(tone)
  const drawn = t => sum(parts(t), part => (part.high - part.low) * (owed(part) ? -1 : 1)) / rise + levelOf(unknown, t) + sum(faction.plan.room, ({ name }) => counted(name, t))
  const off = max(...frames.filter(t => !lifting(t)).map(t => abs(totalAt(t) - drawn(t)))) / 100
  say(off < 50, `in every frame the total is what stands and what is paid, less what hangs, off by at most ${off.toFixed(0)}`)
  say(frames.filter(t => t > 93.7 && t < 104.1).every(t => totalAt(t) === week), 'the total does not move while the water is priced and paid')
  say(faction.plan.close.every(name => ![water.from, ...helps.map(({ by }) => by)].includes(name)), 'no line leaves a job that is closed')
}

const numberIn = text => Number(text.replace(/\D/g, '')) * (text.startsWith('\u2212') ? -1 : 1)
const labelsAt = t => {
  const words = []
  drawLabels(t, { write: (text, _, { fade }) => words.push({ text, fade }) })
  return range(words.length / 2).map(i => ({ name: words[2 * i].text, centi: numberIn(words[2 * i + 1].text) * 100, seen: words[2 * i + 1].fade > 0 }))
}
const checkWritten = () => {
  const names = [...jobs.map(({ name }) => name), unknown]
  const looked = range(18.9 * 60 + 1).map(n => {
    const t = held(89.1 + n / 60), written = labelsAt(t).filter(({ seen }) => seen), unread = names.filter(name => !written.some(label => label.name === name))
    const bare = sum(unread, name => levelOf(name, t) + counted(name, t)), afloat = -done(payment, t)
    const still = !bare && !afloat && names.every(name => levelOf(name, t) === levelOf(name, t - 0.02))
    return { t, still, off: abs(sum(written, ({ centi }) => centi) + bare + afloat - round(totalAt(t) / 100) * 100) / 100 }
  })
  const rests = looked.filter(({ still }) => still), worst = max(...looked.map(({ off }) => off))
  say(rests.length > 700 && rests.every(({ off }) => off < 1e-6), `what is written on the towers adds up to the corner in all ${rests.length} frames in which no tower moves`)
  say(worst < 2, `in all ${looked.length} frames from 89.1 to 108 s it does, with what is still moving, off by at most ${worst.toFixed(2)} from rounding`)
  same('written on the towers at 107.7 s', sum(labelsAt(107.7).filter(({ seen }) => seen), ({ centi }) => centi), planned)
  faction.plan.room.forEach(({ name }) => say(landings[name].every((at, i) => labelsAt(at + 1 / 60).find(label => label.name === name).centi === resultOf(name) + counted(name, at + 1 / 60)), `the label of ${name} counts every ship that lands`))
}

const checkBeads = () => [60, 30].forEach(rate => {
  const steps = range(2 * rate).flatMap(n => {
    const [now, next] = [n, n + 1].map(k => beads(96.2 + k / rate)), long = max(...beads(99))
    return now.flatMap((at, i) => i && at > 0 && now[i - 1] < long ? [{ by: next[i] - at, gap: now[i - 1] - at }] : [])
  })
  const shares = steps.map(({ by, gap }) => by / gap)
  say(steps.length > 20 && steps.every(({ by }) => by > 0) && max(...shares) < 0.42, `the water runs forward, at ${rate} frames a second by at most ${max(...shares).toFixed(2)} of the way to the next drop`)
})

const checkShips = () => {
  const { close, idle, room } = faction.plan, from = name => flights.filter(ship => ship.from === name).length
  say(flights.length === 64 && new Set(flights.map(ship => ship.from + ship.berth)).size === 64, `${flights.length} ships fly, each of them once`)
  const sent = close.map(name => `${from(name)} from ${name}`).join(', ')
  say(close.every(name => from(name) === jobs.find(job => job.name === name).ships) && from(idle.name) === idle.ships, `${sent} and ${from(idle.name)} without a job`)
  say(flights.every(({ leaves, at }) => at - leaves > 0.5), 'no ship lands before it has flown')
  room.forEach(({ name, ships, each }) => {
    say(landings[name].length === ships, `${landings[name].length} lights land on ${name}`)
    same(`${name} grows by ${ships} times ${each / 100}`, added(name, 108), ships * each)
    say(landings[name].every((at, i) => added(name, at) <= i * each && added(name, at + 0.1) >= (i + 1) * each - 0.001), `each ship that lands on ${name} adds one layer`)
  })
  close.forEach(name => same(`${name} is closed`, levelOf(name, 105), 0))
  same('projected', planned, 14937200)
  same('projected, from the towers', planned, sum(jobs, ({ name }) => levelOf(name, 108)) + sum(Object.values(more)) - faction.unknown)
}

const checkBlocks = () => {
  same('the solid block at 108.3 s is this week', solidAt(108.3), week)
  const beats = [108.7, 109.1, 109.5, 109.9]
  beats.forEach((t, i) => same(`the hollow block at ${t} s is this week ${i + 1} times`, grown(t), week * (i + 1)))
  same('the hollow block at 110.05 s is what is projected', grown(110.05), planned)
  say([110.05, 112].every(t => solidAt(t) === week && grown(t) === planned), 'both blocks stand still from 110.05 to 112 s')
}

const checkWallet = () => {
  const { holds, stays, foundry } = faction.wallet, credits = lights => lights * faction.light
  same('the wallet before the train leaves', credits(purse(112.9)), holds)
  same('the wallet when the train is back', credits(purse(114.75)), holds)
  same('the wallet when the rest is built', credits(purse(116.55)), stays)
  same('the second Foundry, one quarter', credits(built(116.55)), foundry / 4)
}

const readAt = (draw, t) => {
  const words = [], keep = (text, fade = 1) => fade === 1 && words.push(text), skip = () => {}
  const brush = { write: (text, _, { fade }) => keep(text, fade), label: (_, text, __, { fade }) => keep(text, fade), through: work => work(), width: () => 1, plate: skip, solid: skip, grains: skip, ribbon: skip }
  draw(t, brush, lens(poseAt(t), { width: 1920, height: 1080 }))
  return words
}
const together = [
  [30.7, 33.3, drawPlatform, [`needs ${till.needed}`, `has ${till.cameIn}`, `${till.short} cr short`]],
  [50.2, 52.2, drawLegend, ['Cash', 'Goods', 'Ships', 'Owners', 'Sales', 'Lost']],
  [72.7, 75.1, drawBalance, ['Still here', 'On its way', 'Lost', 'Unexplained', 'as more']],
  [74.2, 75.1, drawBalance, ['Still here', 'On its way', 'Lost', 'Unexplained', 'as more', 'as less']],
  [78.8, 81, drawRoute, ['Vega', '9,000 out', '6,000 home']],
  [98.1, 101.1, drawWater, ['2,850 water at 8.40 = 23,940', 'what a stranger would charge']],
  [101.9, 104, drawHelps, helps.map(({ text }) => text)],
  [110.1, 112, drawPair, ['Earned this week', '34,510', 'Projected', '149,372']],
]
const checkReading = () => {
  together.forEach(([from, to, draw, words]) => {
    const times = range(floor((to - from) * 60) + 1).map(n => from + n / 60)
    say(times.every(t => words.every(word => readAt(draw, t).includes(word))), `${words.join(', ')}: side by side from ${from} to ${to} s`)
  })
  const [first, last] = [50.2, 52.2].map(look)
  say(hypot(...sub(last.eye, first.eye)) < 0.02 * first.far, 'the camera is still while the lines of the map have their names')
  say(!readAt(drawLegend, says('siding')).length, 'the names are gone before nothing appears from nowhere')
  const escorted = scenes.find(({ draw }) => draw === drawHelps)
  say(helps.every(({ from }) => from >= escorted.from), 'both escort lines are drawn from where they begin')
  const seenAt = t => {
    const words = []
    const keep = (_, text, __, { fade }) => fade > 0.002 && words.push(text), skip = () => {}
    drawPlatform(t, { label: keep, write: skip, plate: skip, solid: skip, through: work => work() }, lens(poseAt(t), { width: 1920, height: 1080 }))
    return words
  }
  say(range(180).map(n => seenAt(25 + n / 60)).every(words => !(words.includes(`${till.cameIn} cr`) && words.includes(`has ${till.cameIn}`))), `${till.cameIn} cr is gone before has ${till.cameIn} appears`)
}

const checkLights = () => {
  const [left, right] = [0, 1].map(side => lights.filter(light => light.side === side).length)
  say(left === each && right === each && count === 2 * each, `${count} lights, ${left} in one tower and ${right} in the other`)
  const off = max(...kinds.map(kind => abs(kind.count - kind.amount / faction.light)))
  say(off < 1, `one light is ${faction.light / 100} cr, no line is off by more than ${off.toFixed(2)} of a light`)
  const moments = [[48.5, 'flying', loose], [52, 'on the map', riding], [68, 'in the towers', resting], [73.5, 'in the pillars', resting]]
  for (const [t, name, is] of moments) {
    const n = range(count).filter(id => is(id, t)).length
    say(n === count, `${n} lights ${name} at ${t} s`)
  }
  const spot = [0, 0, 0], cells = new Set()
  lights.forEach(light => cells.add(cell(bases[light.side], light.slot, spot) ?? spot.join()))
  say(cells.size === count, `${cells.size} cells in the towers, one for each light`)
  const parts = lights.filter(light => light.kind.fate), seats = new Set(parts.map(light => cell(pillars[light.kind.fate], pillarSlot(light), spot) ?? spot.join()))
  say(seats.size === parts.length, `${seats.size} cells in the pillars, one for each light that is gone`)
}

const checkBodies = () => {
  const times = range(40 * 480).map(n => 84 + n / 480), thin = times.filter(t => moodAt(t).walls.some(({ half }) => !(min(...half) >= 1)))
  say(!thin.length, `everything that throws a shadow is at least one unit thick ${thin.slice(0, 6).map(t => t.toFixed(3)).join(' ')}`)
}

const checkPaths = () => {
  const step = 1 / 480, a = [0, 0, 0], b = [0, 0, 0]
  let most = 0, at
  for (let id = 0; id < count; id += 37) for (let t = 37; t < 79; t += 0.0625) {
    whereIs(id, t, a)
    whereIs(id, t + step, b)
    const { kind } = lights[id], far = hypot(...sub(a, b))
    const whirls = riding(id, t) && far > 0.8 * min(kind.path.long, 1000)
    if (!whirls && far > most) [most, at] = [far, t]
  }
  say(most < 420, `no light jumps: at most ${most.toFixed(0)} units in 1/480 s, at ${at.toFixed(2)} s`)
}

const ahead = ({ turn, tilt }) => {
  const a = turn * PI / 180, b = tilt * PI / 180
  return [sin(a) * cos(b), cos(a) * cos(b), -sin(b)]
}
const look = t => {
  const pose = poseAt(t)
  return { eye: place(pose), way: ahead(pose), far: pose.far, zoom: log(tan(pose.view * PI / 360)), lift: pose.lift ?? 0, lean: (pose.roll ?? 0) * PI / 180 }
}

const speeds = {
  position: (a, b) => scale(sub(b.eye, a.eye), 1 / a.far),
  direction: (a, b) => sub(b.way, a.way),
  distance: (a, b) => [log(b.far / a.far), 0, 0],
  framing: (a, b) => [b.zoom - a.zoom, b.lift - a.lift, 0],
  lean: (a, b) => [b.lean - a.lean, 0, 0],
}

const bends = (speed, h) => t => {
  const [a, b, c] = [t - h, t, t + h].map(look)
  return hypot(...sub(scale(speed(b, c), 1 / h), scale(speed(a, b), 1 / h)))
}

const checkCamera = () => {
  const frames = range(ceil(length * 60) - 1)
  const views = [...frames, frames.length].map(n => look(n / 60))
  say(views.every(({ eye, far }) => eye.every(Number.isFinite) && far > 0), 'the camera is defined in every frame')
  for (const [name, speed] of Object.entries(speeds)) {
    const steps = frames.map(n => hypot(...speed(views[n], views[n + 1])))
    const most = steps.indexOf(max(...steps))
    say(steps[most] < 0.15, `${name}: at most ${steps[most].toFixed(4)} a frame, at ${(most / 60).toFixed(2)} s`)
    const coarse = bends(speed, 1 / 240), fine = bends(speed, 1 / 960)
    const jumps = range(length * 120 - 4, 2).map(n => n / 120).filter(t => fine(t) > 0.02 && fine(t) > 0.7 * coarse(t))
    say(!jumps.length, `${name}: the speed never jumps ${jumps.slice(0, 6).map(t => t.toFixed(2)).join(' ')}`)
  }
  const turns = frames.map(n => acos(min(1, dot(views[n].way, views[n + 1].way))) * 180 / PI)
  console.log(`      fastest turn ${(max(...turns) * 60).toFixed(0)} degrees a second, at ${(turns.indexOf(max(...turns)) / 60).toFixed(2)} s`)
}

checkStation()
checkFaction()
checkPage()
checkJobs()
checkSlab()
checkTotal()
checkWritten()
checkBeads()
checkShips()
checkBlocks()
checkWallet()
checkReading()
checkLights()
checkBodies()
checkPaths()
checkCamera()
if (wrong) process.exitCode = 1
