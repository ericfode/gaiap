import { length } from './clock.js'
import { faction, station, twins } from './faction.js'
import { back, gone, till, totals, twin } from './ledger.js'
import { count, each, kinds, lights } from './crowd.js'
import { loose, resting, riding, whereIs } from './journey.js'
import { bases, cell, pillars, pillarSlot } from './towers.js'
import { bars, report } from './page.js'
import { place } from './camera.js'
import { poseAt } from './path.js'
import { abs, acos, ceil, cos, dot, hypot, log, max, min, PI, range, scale, sin, sub, sum, tan } from './math.js'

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
  same('came in, still here plus gone', totals.cameIn, totals.stillHere + totals.gone)
  same('came in, and the lines that carry it', totals.cameIn, sum(kinds.filter(kind => !kind.side), kind => kind.amount))
  same('gone, and the lines that carry it', totals.gone, sum(kinds.filter(kind => kind.fate), kind => kind.amount))
  say(back.more > gone.more && back.less < gone.less, `more is ${back.more / 100} for ${gone.more / 100}, less is ${back.less / 100} for ${gone.less / 100}`)
  twin.forEach(({ cost, cameIn, used, made }) => say(cameIn - used === made && cameIn === twins.sold * twins.price, `a unit that cost ${cost}: ${cameIn} less ${used} is ${made}`))
}

const checkPage = () => [84, 88, 112].forEach(t => {
  const row = Object.fromEntries(report(t).map(({ name, centi }) => [name, centi]))
  same(`the page at ${t} s balances, one route ${row['Lost on one route'] / 100}`, row['Came in'], row['Still here'] + row.Gone)
  Object.entries(bars).forEach(([name, list]) => t === 84 && same(`the bar of ${name}`, row[name], sum(list, ([, centi]) => centi)))
})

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

const checkPaths = () => {
  const step = 1 / 480, a = [0, 0, 0], b = [0, 0, 0]
  let most = 0, at
  for (let id = 0; id < count; id += 37) for (let t = 37; t < 79; t += 0.0625) {
    whereIs(id, t, a)
    whereIs(id, t + step, b)
    const { kind } = lights[id], far = hypot(...sub(a, b))
    const round = riding(id, t) && far > 0.8 * min(kind.path.long, 1000)
    if (!round && far > most) [most, at] = [far, t]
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
checkLights()
checkPaths()
checkCamera()
if (wrong) process.exitCode = 1
