import { faction } from './faction.js'
import { freed, jobs } from './ledger.js'
import { ease, max, mix, range, sum } from './math.js'

const { room } = faction.plan
const last = 107.4, tick = 0.7 / 6
const crowds = {
  Exchange: [1, 2, 2, 3].flatMap(ships => [0, 1, 1, 0, 1].map(beat => beat * ships)),
  Freight: [1, 2, 2, 3].flatMap(ships => range(5).map(() => ships)),
}
const timesOf = name => crowds[name].flatMap((ships, k) => range(ships).map(early => last - (crowds[name].length - 1 - k) * tick - early * tick / 4)).sort((a, b) => a - b)

export const landings = Object.fromEntries(room.map(({ name }) => [name, timesOf(name)]))
export const layers = Object.fromEntries(room.map(({ name, each }) => [name, each]))
const landed = (name, t) => sum(landings[name] ?? [], at => ease(t, at, at + 0.1))
export const added = (name, t) => (layers[name] ?? 0) * landed(name, t)
export const counted = (name, t) => (layers[name] ?? 0) * (landings[name] ?? []).filter(at => t >= at).length

const lifts = [104.5, 106.05]
const fleet = Object.fromEntries(jobs.map(({ name, ships }) => [name, ships]))
const arrivals = Object.entries(landings).flatMap(([name, times]) => times.map((at, k) => ({ to: name, at, seat: fleet[name] + k }))).sort((a, b) => a.at - b.at)
const free = freed.flatMap(({ name, ships }) => range(ships).map(k => ({ from: name, berth: fleet[name] - 1 - k })))
export const flights = free.map((ship, i) => ({ ...ship, ...arrivals[i], leaves: mix(...lifts, i / (free.length - 1)) }))

export const empty = Object.fromEntries(faction.plan.close.map(name => [name, max(...flights.filter(({ from }) => from === name).map(({ leaves }) => leaves))]))
