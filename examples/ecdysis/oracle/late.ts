import type { FactJson } from "../packages/accounting/src/index.ts"
import { Books, HOUR, type Order, Pilot, START, type Seen, type World, assignmentOf, at, cr, gain, treasuryRead } from "./world.ts"

type Change = (seen: Seen) => void
type Json = { readonly [key: string]: FactJson }

const OPENED = START - HOUR
const work: Order = {
  id: "trade-ore", title: "Trade ore at Aurora", kind: "revenue", parent: null, base: "aurora", why: "Every answer about a trade can come too late",
  budgetCenti: null, budgetPilots: 1, assignedPilots: 1, procedure: "proc:trade-ore@1", params: {}, revisions: 1,
}

const books = new Books()
const trader = new Pilot(books.facts, "pilot-1", { credits: cr(1000), fuel: 50n, base: "aurora", poi: "aurora" })
let minute = 0
let asked = 0
const next = (): number => { minute += 1; return at(0, minute) }
const fill = (counterparty: string, quantity: number, price: number, bonus: Json = {}) =>
  ({ counterparty, quantity, price_each: price, subtotal: quantity * price, source: "exchange", ...bonus })

const late = (name: string, args: Json, details: Json, before: Change, answer: Change = () => {}, after: Change = () => {}): void => {
  asked += 1
  const requestId = `request-${String(asked)}`
  trader.command(next(), name, () => {}, { args, outcome: "ambiguous", requestId })
  trader.observe(next(), before)
  trader.resolve(next(), name, requestId, details, answer)
  trader.observe(next(), after)
}

trader.seen.storage = { aurora: {} }
trader.seen.buyEscrow = 0n
trader.seen.sellEscrow = {}
trader.open(at(0))
trader.assign(at(0), assignmentOf(work, work.id))
books.note(treasuryRead(at(0), 0n))

trader.command(next(), "spacemolt/buy", (seen) => { seen.credits -= cr(40); gain(seen.cargo, "ore", 20n) }, {
  args: { id: "ore", quantity: 20 }, details: { item_id: "ore", quantity: 20, total_cost: 40, fills: [fill("vega", 20, 2)] },
})
late("spacemolt/sell", { id: "ore", quantity: 5 }, { item_id: "ore", quantity_sold: 5, total_earned: 15, fills: [fill("vega", 5, 3)] },
  (seen) => { seen.credits += cr(15); gain(seen.cargo, "ore", -5n) })
late("spacemolt/sell", { id: "ore", quantity: 4 }, { item_id: "ore", quantity_sold: 4, total_earned: 12, fills: [fill("kestrel", 4, 3, { reserve_bonus: 1 })] },
  () => {}, (seen) => { seen.credits += cr(13); gain(seen.cargo, "ore", -4n) })
late("spacemolt_market/create_buy_order", { item_id: "water", quantity: 10, price_each: 9 },
  { order_id: "bid-1", item_id: "water", quantity: 10, price_each: 9, quantity_listed: 10, listing_fee: 0, total_escrowed: 94, remaining_escrowed: 94 },
  (seen) => { seen.credits -= cr(94) }, (seen) => { seen.buyEscrow = cr(90) })
trader.observe(next(), (seen) => { seen.buyEscrow = cr(54); seen.storage = { aurora: { water: 4n } } }, [
  { name: "exchange_fill", detail: { side: "buy", itemId: "water", quantity: 4, priceEach: 9, baseId: "aurora", orderId: "bid-1", counterpartyPilotId: "vega" } },
])
late("spacemolt_market/cancel_order", { order_id: "bid-1" }, { order_id: "bid-1", returned_credits: 56.4 },
  () => {}, (seen) => { seen.credits += cr(56.4); seen.buyEscrow = 0n })
trader.command(next(), "spacemolt_storage/deposit", (seen) => { gain(seen.cargo, "ore", -2n); seen.storage = { aurora: { water: 4n, ore: 2n } } }, {
  args: { target: "self", item_id: "ore", quantity: 2 }, details: { item_id: "ore", quantity: 2 },
})
late("spacemolt_market/create_sell_order", { item_id: "ore", quantity: 6, price_each: 5 },
  { order_id: "ask-1", item_id: "ore", quantity: 6, price_each: 5, quantity_listed: 6, listing_fee: 0, from_cargo: 4, from_storage: 2 },
  (seen) => { gain(seen.cargo, "ore", -4n) }, (seen) => { seen.storage = { aurora: { water: 4n } }; seen.sellEscrow = { aurora: { ore: 6n } } })
late("spacemolt_market/cancel_order", { order_id: "ask-1" }, { order_id: "ask-1", delivered_to: "storage", returned_items: { item_id: "ore", quantity: 6 } },
  () => {}, (seen) => { seen.storage = { aurora: { water: 4n, ore: 6n } }; seen.sellEscrow = { aurora: {} } })
late("spacemolt/sell", { id: "ore", quantity: 3 }, { item_id: "ore", quantity_sold: 3, total_earned: 9, fills: [fill("vega", 3, 3)] },
  (seen) => { seen.credits += cr(8); gain(seen.cargo, "ore", -3n) })
books.arrive(next())

export const world: World = {
  name: "late",
  slices: [{ name: "rows", booksMs: START, fromMs: START, untilMs: START + HOUR, takenAtMs: at(1), epoch: "" }],
  nowMs: at(1),
  windowHours: 1,
  openedAtMs: OPENED,
  orders: [work],
  facilities: {},
  actions: books.actions,
}
