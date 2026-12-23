import { faction, station } from './faction.js'
import { amount, till, totals, wrecks } from './ledger.js'
import { day, night } from './tone.js'
import { faced, filled, inset, leaves, onPage, shrink, small, turnPage } from './sheet.js'
import { kinds } from './crowd.js'
import { unit } from './map.js'
import { drawSmall, lightSmall } from './network.js'
import { ease, scale, sub, sum } from './math.js'

const vega = faction.routes.find(route => route.name === 'Vega')
const exchange = faction.routes.find(route => route.name === 'Exchange')
const left = 9
const right = 88
export const perCredit = (right - left) / totals.cameIn

export const report = [
  { name: 'Came in', centi: totals.cameIn, v: 84, main: true },
  { name: 'Still here', centi: totals.stillHere, v: 67.5, main: true },
  { name: 'Gone', centi: totals.gone, v: 51, main: true },
  { name: 'Exchange sales', centi: exchange.returned, v: 36 },
  { name: 'Ships lost in battle', plain: `${wrecks.length}`, v: 28 },
  { name: `Lost on ${vega.name}`, centi: vega.spent - vega.returned, v: 20 },
  { name: `${station.name}, short tomorrow`, centi: till.short * 100, v: 7, size: 5.6, main: true },
]

export const bars = {
  'Came in': kinds.filter(kind => !kind.side).map(kind => [kind.name === 'owners' ? day.fund : day.trade, kind.amount]),
  'Still here': [[day.ink, faction.kept.cash], [day.goods, faction.kept.stock], [day.build, faction.kept.ships], [day.trade, faction.away]],
  Gone: [[day.soft, totals.gone - faction.lost], [day.short, faction.lost]],
}

export const begins = name => left + (name === 'Gone' ? totals.stillHere * perCredit : 0)

const printed = t => 1 - ease(t, 87.9, 90.0) + ease(t, 116.75, 117.3)
const worded = t => printed(t) * (1 - ease(t, 117.4, 117.75))

const makePrint = (t, brush) => {
  const turn = turnPage(t)
  const at = (u, v, lift = 6) => turn(onPage(u, v, lift))
  const origin = at(0, 0), across = scale(sub(at(1, 0), origin), 1 / unit), up = scale(sub(at(0, 1), origin), 1 / unit)
  return {
    text: (text, u, v, size, look) => brush.write(text, at(u, v), { size: size * unit, right: across, up, tone: day.ink, fade: worded(t), ...look }),
    box: (u, v, w, h, tone, fade = printed(t)) => brush.plate(at(u + w / 2, v + h / 2), scale(across, w / 2 * unit), scale(up, h / 2 * unit), { fill: tone, fade }),
  }
}

const drawRow = (row, print) => {
  const size = row.size ?? (row.main ? 7.2 : 5)
  print.text(row.name, row.main ? left : left + 7, row.v, size, { face: row.main ? 'bold' : 'plain' })
  print.text(row.plain ?? amount(row.centi, 2), right, row.v, size, { face: row.main ? 'heavy' : 'bold', even: true, align: 1 })
}

const drawBars = print => {
  for (const [name, list] of Object.entries(bars)) {
    const { v } = report.find(row => row.name === name)
    let done = sum(list, ([, centi]) => centi)
    for (const [tone, centi] of list.toReversed()) {
      print.box(begins(name), v - 5, done * perCredit, 2.6, tone)
      done -= centi
    }
  }
}

const drawPrint = (t, brush) => {
  if (!printed(t)) return
  const print = makePrint(t, brush)
  print.text(faction.name, left, 99.5, 8, { face: 'heavy' })
  for (const v of [94.5, 42.9, 15.8]) print.box(left, v, right - left, 0.28, day.soft, worded(t))
  report.forEach(row => drawRow(row, print))
  drawBars(print)
  print.box(inset.u, inset.v, inset.wide, inset.tall, scale(night.ground, 0.6))
}

const settled = t => {
  const turn = turnPage(t)
  return p => turn(shrink(p))
}

export const drawPage = (t, brush, camera) => {
  const quads = [...leaves(t, camera.eye), ...filled(1 - printed(t))]
  quads.forEach(({ at, right, up, tone, fade }) => brush.paper(at, right, up, tone, fade))
  if (faced(t, camera.eye)) drawPrint(t, brush)
  quads.filter(({ lit }) => lit).forEach(({ at, right, up }) => brush.shine(at, right, up, 1))
}

const alive = t => printed(t) * (1 - ease(t, 121.3, 122.2))

export const drawLiving = (t, brush, camera) => {
  const shown = alive(t)
  if (faced(t, camera.eye) && shown) drawSmall(t, brush, settled(t), small, shown)
}

export const lightLiving = (a, b, brush, camera) => {
  const shown = alive(a)
  if (faced(a, camera.eye) && shown) lightSmall(a, b, brush, settled(a), shown * 1.1, small * 26)
}
