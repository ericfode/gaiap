import { faction, station, twins } from './faction.js'
import { floor, sum } from './math.js'

export const till = {
  cameIn: station.guests * station.price,
  used: station.units * station.cost,
  needed: station.units * station.tomorrow,
}
till.earned = till.cameIn - till.used
till.short = till.needed - till.cameIn

export const twin = twins.cost.map(cost => {
  const cameIn = twins.sold * twins.price, used = twins.sold * cost + twins.fee
  return { cost, cameIn, used, made: cameIn - used }
})

const { owners, routes, lost, away, unknown, kept } = faction
const better = routes.filter(route => route.returned > route.spent)
const worse = routes.filter(route => route.returned <= route.spent)

export const gone = {
  more: sum(better, route => route.spent),
  less: sum(worse, route => route.spent),
  lost, away, unknown,
}
export const back = { more: sum(better, route => route.returned), less: sum(worse, route => route.returned) }
export const totals = {
  cameIn: owners + sum(routes, route => route.returned),
  stillHere: sum(Object.values(kept)),
  gone: sum(Object.values(gone)),
}

export const amount = (centi, digits = centi % 100 ? 2 : 0) => {
  const whole = String(floor(centi / 100)).replace(/\B(?=(\d{3})+$)/g, ',')
  return digits ? `${whole}.${String(centi % 100).padStart(2, '0')}` : whole
}
