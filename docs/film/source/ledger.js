import { faction, station } from './faction.js'
import { floor, sum } from './math.js'

export const till = {
  cameIn: station.guests * station.price,
  used: station.units * station.cost,
  needed: station.units * station.tomorrow,
}
till.earned = till.cameIn - till.used
till.short = till.needed - till.cameIn

const { owners, routes, lost, away, unknown, kept, plan } = faction
const better = routes.filter(route => route.returned > route.spent)
const worse = routes.filter(route => route.returned <= route.spent)

export const gone = {
  more: sum(better, route => route.spent),
  less: sum(worse, route => route.spent),
  lost, unknown,
}
export const back = { more: sum(better, route => route.returned), less: sum(worse, route => route.returned) }
export const totals = {
  cameIn: owners + sum(routes, route => route.returned),
  stillHere: sum(Object.values(kept)) + away,
  gone: sum(Object.values(gone)),
}

const idle = { spent: 0, returned: 0 }
const earned = ({ name, wrecks = [] }) => {
  const { spent, returned } = routes.find(route => route.name === name) ?? idle
  return returned - spent - sum(wrecks)
}
export const jobs = faction.jobs.map(job => ({ ...job, result: earned(job) })).sort((a, b) => b.result - a.result)
export const wrecks = faction.jobs.flatMap(job => job.wrecks ?? [])
export const resultOf = name => jobs.find(job => job.name === name).result

export const water = { ...faction.water, worth: faction.water.units * faction.water.price }
export const freed = [...jobs.filter(job => plan.close.includes(job.name)), plan.idle]
export const more = Object.fromEntries(plan.room.map(({ name, ships, each }) => [name, ships * each]))
export const week = sum(jobs, job => job.result) - unknown
export const planned = week - sum(plan.close, resultOf) + sum(Object.values(more))

export const amount = (centi, digits = centi % 100 ? 2 : 0) => {
  const whole = String(floor(centi / 100)).replace(/\B(?=(\d{3})+$)/g, ',')
  return digits ? `${whole}.${String(centi % 100).padStart(2, '0')}` : whole
}
