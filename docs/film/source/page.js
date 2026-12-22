import { faction } from './faction.js'
import { amount, till, totals } from './ledger.js'
import { day, night } from './tone.js'
import { faced, inset, leaves, onPage, turnPage } from './sheet.js'
import { kinds } from './crowd.js'
import { unit } from './map.js'
import { says } from './clock.js'
import { drawSmall, lightSmall } from './network.js'
import { shrink, small } from './town.js'
import { crowded } from './city.js'
import { ease, mix, scale, sub, sum } from './math.js'

const forged = 86.9
const vega = faction.routes.find(route => route.name === 'Vega')
const exchange = faction.routes.find(route => route.name === 'Exchange')
const missing = vega.spent - vega.returned
const left = 9
const right = 88
export const perCredit = (right - left) / totals.cameIn

const lying = t => t > forged && t < 100 ? missing - missing / 10 : 0

export const report = t => {
  const lie = lying(t)
  return [
    { name: 'Came in', centi: totals.cameIn, v: 84, main: true },
    { name: 'Still here', centi: totals.stillHere + lie, v: 67.5, main: true },
    { name: 'Gone', centi: totals.gone - lie, v: 51, main: true },
    { name: 'Exchange sales', centi: exchange.returned, v: 36, open: true },
    { name: 'Ships lost in battle', plain: `${faction.seen.wrecks}`, v: 28, open: true },
    { name: 'Lost on one route', centi: missing - lie, v: 20 },
    { name: 'Short tomorrow', centi: till.short * 100, v: 7, main: true },
  ]
}

export const bars = {
  'Came in': kinds.filter(kind => !kind.side).map(kind => [kind.name === 'owners' ? day.fund : day.trade, kind.amount]),
  'Still here': [[day.ink, faction.kept.cash], [day.goods, faction.kept.stock], [day.build, faction.kept.ships]],
  Gone: [[day.soft, totals.gone - faction.lost], [day.short, faction.lost]],
}

export const begins = name => left + (name === 'Gone' ? totals.stillHere * perCredit : 0)

const kept = t => 1 - ease(t, 115, 115.9)

const makePrint = (t, brush, clear = kept(t)) => {
  const turn = turnPage(t)
  const at = (u, v, lift = 6) => turn(onPage(u, v, lift))
  const origin = at(0, 0), across = scale(sub(at(1, 0), origin), 1 / unit), up = scale(sub(at(0, 1), origin), 1 / unit)
  return {
    text: (text, u, v, size, look) => brush.write(text, at(u, v), { size: size * unit, right: across, up, ...look, fade: (look.fade ?? 1) * clear }),
    box: (u, v, w, h, look) => brush.plate(at(u + w / 2, v + h / 2), scale(across, w / 2 * unit), scale(up, h / 2 * unit), look),
    eye: (u, v, size, look) => brush.eye(at(u, v), { size: size * unit, right: across, up, ...look, fade: look.fade * clear }),
  }
}

const checks = says('honest', 1), trusts = says('honest', 2)

const drawFigure = (t, row, print, size) => {
  const text = row.plain ?? amount(row.centi, 2)
  const trusted = t > 105 && !row.open ? ease(t, trusts, trusts + 0.5) : 0
  const checked = row.open ? ease(t, checks, checks + 0.4) : 0
  const face = row.main || checked > 0.5 ? 'heavy' : 'bold'
  if (trusted < 1) print.text(text, right, row.v, size, { face, even: true, align: 1, tone: day.ink, fade: 1 - trusted })
  if (trusted) print.text(text, right, row.v, size, { face: 'dashed', even: true, align: 1, tone: day.ink, fade: trusted })
  if (checked) print.eye(left + 2, row.v + size * 0.36, 6.6, { tone: day.trade, fade: checked })
}

const drawRow = (t, row, print) => {
  const size = row.main ? 7.2 : 5
  print.text(row.name, row.main ? left : left + 7, row.v, size, { face: row.main ? 'bold' : 'plain', tone: day.ink })
  drawFigure(t, row, print, size)
}

const drawBars = (t, print) => {
  for (const [name, list] of Object.entries(bars)) {
    const row = report(t).find(row => row.name === name)
    let done = sum(list, ([, centi]) => centi)
    for (const [tone, centi] of list.toReversed()) {
      print.box(begins(name), row.v - 5, done * perCredit, 2.6, { fill: tone, fade: 1 })
      done -= centi
    }
  }
}

const drawPrint = (t, brush) => {
  const print = makePrint(t, brush)
  print.text(faction.name, left, 99.5, 8, { face: 'heavy', tone: day.ink })
  for (const v of [94.5, 42.9, 15.8]) print.box(left, v, right - left, 0.28, { fill: day.soft, fade: kept(t) })
  report(t).forEach(row => drawRow(t, row, print))
  drawBars(t, print)
  print.box(inset.u, inset.v, inset.wide, inset.tall, { fill: scale(night.ground, 0.6), fade: 1 })
}

const settled = t => {
  const turn = turnPage(t)
  return p => turn(shrink(p))
}

const asleep = t => t > 90.4 && t < 108

const drawPaper = (t, brush, camera) => {
  const quads = leaves(t, camera.eye)
  quads.forEach(({ at, right, up, tone, fade }) => brush.paper(at, right, up, tone, fade))
  if (faced(t, camera.eye)) drawPrint(t, brush)
  quads.filter(({ lit }) => lit).forEach(({ at, right, up, fade }) => brush.shine(at, right, up, fade))
}

export const drawPage = (t, brush, camera) => {
  if (!asleep(t)) drawPaper(t, brush, camera)
}

const dusk = t => ease(t, 88.6, 90.4) * (1 - ease(t, 108, 109))

const alive = t => crowded(t) * (1 - ease(t, 121.3, 122.2))

export const drawLiving = (t, brush, camera) => {
  const shown = alive(t)
  if (faced(t, camera.eye) && shown) drawSmall(t, brush, settled(t), small, shown, mix(1, 0.3, dusk(t)))
}

export const lightLiving = (a, b, brush, camera) => {
  const shown = alive(a), dark = dusk(a)
  if (faced(a, camera.eye) && shown) lightSmall(a, b, brush, settled(a), shown * mix(1.1, 1.3, dark), small * mix(26, 9, dark))
}
