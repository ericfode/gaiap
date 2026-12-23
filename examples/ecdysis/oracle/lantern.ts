import {
  Books, HOUR, type Order, Pilot, START, type World, assignmentOf, at, bunkerRead, cr, factionStorageRead, gain, marketRead,
  stationRead, treasuryRead,
} from "./world.ts"

const OPENED = START - HOUR
const TWO_WEEKS = 14 * 24 * HOUR

const order = (id: string, title: string, kind: Order["kind"], base: string, why: string, procedure: string, extra: Partial<Order> = {}): Order => ({
  id, title, kind, base, why, procedure, parent: null, budgetCenti: null, budgetPilots: 1, assignedPilots: 1, params: {}, revisions: 1, ...extra,
})

const orders: readonly Order[] = [
  order("lantern-steel", "Make steel at Foundry", "production", "foundry", "Steel sells for more than its ore and labor", "proc:station-craft@1", {
    budgetCenti: cr(400), params: { itemId: "steel", outputQty: 10, inputs: [{ itemId: "ore", qty: 20 }], targetBaseId: "foundry" }, revisions: 2,
    flows: { "item:foundry:steel": 10, "item:foundry:ore": -20 },
  }),
  order("mine-ore", "Mine ore at Quarry", "production", "foundry", "Foundry needs ore", "proc:mine-haul@1", {
    parent: "lantern-steel", params: { itemId: "ore", qty: 20, targetBaseId: "foundry" }, flows: { "item:foundry:ore": 20 },
  }),
  order("trade-water", "Trade water into Aurora", "revenue", "aurora", "Guests at Aurora pay for water", "proc:shuttle-water@1", {
    budgetCenti: cr(600), params: { itemId: "water", qty: 16, sourceBaseId: "borealis", targetBaseId: "aurora" }, flows: { "item:aurora:water": 16 },
  }),
  order("keep-aurora", "Keep Aurora running", "upkeep", "aurora", "Aurora must never run out of water", "proc:station-keeping@1", { assignedPilots: 0 }),
  order("guard-lanes", "Guard the lanes", "defense", "aurora", "Raiders cost more than guards", "proc:guard-lanes@1"),
  order("grow-foundry", "Build a smelter at Foundry", "investment", "foundry", "A smelter doubles steel output", "proc:build-foundry@1", { assignedPilots: 0 }),
  order("carry-freight", "Carry freight for others", "logistics", "aurora", "Empty holds earn nothing", "proc:shuttle-freight@1", { assignedPilots: 0 }),
]

const orderNamed = (id: string): Order => {
  const found = orders.find((candidate) => candidate.id === id)
  if (found === undefined) throw new Error(`no order ${id}`)
  return found
}

const fill = (counterparty: string, quantity: number, price: number) => ({ counterparty, quantity, price_each: price, subtotal: quantity * price, source: "exchange" })

const books = new Books()
const duty = (id: string, revision = 1) => assignmentOf(orderNamed(id), orderNamed(id).parent ?? id, revision)

const miner = new Pilot(books.facts, "pilot-1", { credits: cr(100), fuel: 60n, base: "foundry", poi: "foundry" })
const trader = new Pilot(books.facts, "pilot-2", { credits: cr(1000), fuel: 40n, base: "borealis", poi: "borealis" })
const guard = new Pilot(books.facts, "pilot-3", { credits: cr(200), fuel: 50n, base: "aurora", poi: "aurora", cargo: { round: 10n, water: 5n } })
const recruit = new Pilot(books.facts, "pilot-4", { credits: cr(100), fuel: 30n, base: "aurora", poi: "aurora" })

miner.open(at(0))
trader.open(at(0))
guard.open(at(0))
miner.assign(at(0), duty("mine-ore"))
trader.assign(at(0), duty("trade-water"))
guard.assign(at(0), duty("guard-lanes"))
books.note(
  treasuryRead(at(0), cr(5000)),
  marketRead(at(0), "aurora", [{ item: "water", bids: [[14, 20]], asks: [[15, 30]] }]),
  marketRead(at(0), "foundry", [{ item: "steel", bids: [[30, 50]], asks: [[34, 50]] }, { item: "ore", bids: [[2, 100]], asks: [[3, 100]] }]),
  marketRead(at(0), "borealis", [{ item: "water", bids: [[9, 50]], asks: [[10, 100]] }]),
  bunkerRead(at(0), "aurora", 100),
)
books.arrive(at(0, 1))

books.act({
  kind: "declare_station", atMs: at(0, 2),
  station: { baseId: "aurora", baseName: "Aurora", systemId: "system-1", bookValueCenti: 2_000_000, dailyRentCenti: 4_800, why: "Lantern founded Aurora before these books" },
})

books.note(stationRead(at(0, 5), "aurora", 4, 0), factionStorageRead(at(0, 5), "aurora", { water: 40, steel: 3 }))
books.arrive(at(0, 6))

trader.command(at(0, 1), "spacemolt/buy", (seen) => { seen.credits -= cr(200); gain(seen.cargo, "water", 20n) }, {
  args: { id: "water", quantity: 20 }, details: { item_id: "water", quantity: 20, total_cost: 200, fills: [fill("Station Market", 20, 10)] },
})
trader.command(at(0, 2), "spacemolt/refuel", (seen) => { seen.credits -= cr(20); seen.fuel += 10n }, {
  args: { quantity: 10 }, details: { fuel: 10, cost: 20, source: "station" },
})
miner.command(at(0, 3), "spacemolt/travel", (seen) => { seen.fuel -= 3n; seen.base = null; seen.poi = "quarry" }, { args: { id: "quarry" } })
trader.command(at(0, 3), "spacemolt_market/create_buy_order", (seen) => { seen.credits -= cr(91); seen.buyEscrow = cr(90) }, {
  args: { item_id: "water", quantity: 10, price_each: 9 },
  details: { order_id: "bid-1", item_id: "water", quantity: 10, price_each: 9, quantity_filled: 0, quantity_listed: 10, listing_fee: 1 },
})
miner.command(at(0, 5), "spacemolt/mine", (seen) => { gain(seen.cargo, "ore", 10n) })
miner.command(at(0, 8), "spacemolt/mine", (seen) => { gain(seen.cargo, "ore", 10n) })
miner.command(at(0, 10), "spacemolt/travel", (seen) => { seen.fuel -= 4n; seen.base = "foundry"; seen.poi = "foundry" }, { args: { id: "foundry" } })
miner.command(at(0, 12), "spacemolt_storage/deposit", (seen) => { gain(seen.cargo, "ore", -20n) }, {
  args: { target: "faction", item_id: "ore", quantity: 20 },
})
miner.assign(at(0, 13), duty("lantern-steel", 2))
miner.command(at(0, 14), "spacemolt_facility/job_add", () => {}, {
  args: { facility_id: "furnace-1", source: "faction", deliver_to: "faction", quantity: 5 },
  details: {
    job_id: "job-1", facility_id: "furnace-1", runs: 5, produces: [{ item_id: "steel", quantity: 2 }],
    escrowed: { inputs: [{ item_id: "ore", quantity: 20 }], labor: 30 },
  },
})
miner.mark(at(0, 15))
books.arrive(at(0, 20))

guard.command(at(0, 10), "spacemolt/travel", (seen) => { seen.fuel -= 5n; seen.base = null; seen.poi = "lane-1" }, { args: { id: "lane-1" } })
guard.command(at(0, 20), "spacemolt/attack", (seen) => { seen.fuel -= 1n; seen.credits += cr(75); gain(seen.cargo, "round", -5n) }, {
  args: { target: "raider-1" }, details: { bounty: 75 },
})
guard.command(at(0, 25), "spacemolt_salvage/loot", (seen) => { gain(seen.cargo, "scrap", 3n) }, { args: { id: "wreck-1" } })
guard.command(at(0, 26), "spacemolt_salvage/scrap", (seen) => { seen.credits += cr(10); gain(seen.cargo, "steel", 1n) }, { args: { id: "wreck-1", mode: "field" } })
trader.observe(at(0, 30), (seen) => { seen.buyEscrow = cr(54); seen.storage = { borealis: { water: 4n } } }, [
  { name: "exchange_fill", detail: { side: "buy", itemId: "water", quantity: 4, priceEach: 9, baseId: "borealis", orderId: "bid-1", counterpartyPilotId: "vega-trader" } },
])
trader.command(at(0, 32), "spacemolt_faction_commerce/create_buy_order", () => {}, {
  args: { item_id: "water", quantity: 10, price_each: 9.5 },
  details: { order_id: "bid-2", item_id: "water", quantity: 10, price_each: 9.5, quantity_filled: 0, total_escrowed: 95, listing_fee: 0.95 },
})
trader.observe(at(0, 34), () => {}, [
  { name: "exchange_fill", detail: { factionOrder: true, side: "buy", itemId: "water", quantity: 6, priceEach: 9.5, baseId: "borealis", orderId: "bid-2" } },
])
guard.command(at(0, 35), "spacemolt/travel", (seen) => { seen.fuel -= 5n; seen.base = "aurora"; seen.poi = "aurora" }, { args: { id: "aurora" } })
trader.command(at(0, 36), "spacemolt_market/cancel_order", () => {}, {
  args: { order_id: "bid-2" }, details: { order_id: "bid-2", faction_order: true, returned_credits: 38 },
})
guard.command(at(0, 38), "spacemolt_salvage/insure", (seen) => { seen.credits -= cr(15) }, { details: { premium: 15, policy_id: "policy-1", coverage: 200 } })
trader.command(at(0, 40), "spacemolt_market/cancel_order", (seen) => { seen.credits += cr(54); seen.buyEscrow = 0n }, {
  args: { order_id: "bid-1" }, details: { order_id: "bid-1", returned_credits: 54 },
})
guard.command(at(0, 40), "spacemolt_shipping/post", (seen) => { seen.credits -= cr(20); gain(seen.cargo, "water", -5n) }, {
  args: { destination_base_id: "borealis", carrier: "kestrel", reward: 20, items: [{ item_id: "water", quantity: 5 }] }, details: { shipment_id: "shipment-1" },
})
trader.command(at(0, 41), "spacemolt_storage/withdraw", (seen) => { gain(seen.cargo, "water", 4n); seen.storage = { borealis: {} } }, {
  args: { target: "self", item_id: "water", quantity: 4 },
})
books.arrive(at(0, 45))

trader.command(at(0, 45), "spacemolt/travel", (seen) => { seen.fuel -= 6n; seen.base = "aurora"; seen.poi = "aurora"; seen.storage = undefined }, { args: { id: "aurora" } })
trader.command(at(0, 50), "spacemolt_storage/deposit", (seen) => { gain(seen.cargo, "water", -16n) }, {
  args: { target: "faction", item_id: "water", quantity: 16 },
})
trader.command(at(0, 52), "spacemolt/sell", (seen) => { seen.credits += cr(58); gain(seen.cargo, "water", -4n) }, {
  args: { id: "water", quantity: 4 }, details: { item_id: "water", quantity_sold: 4, total_earned: 60, sales_tax: 2, fills: [fill("kestrel", 4, 15)] },
})
trader.command(at(0, 53), "spacemolt_storage/deposit", (seen) => { gain(seen.cargo, "water", -2n) }, {
  args: { target: "pilot-1", item_id: "water", quantity: 2 },
})
trader.command(at(0, 54), "spacemolt_storage/deposit", (seen) => { gain(seen.cargo, "water", -1n) }, {
  args: { target: "vega-trader", item_id: "water", quantity: 1 },
})
trader.command(at(0, 55), "spacemolt_storage/deposit", (seen) => { seen.credits -= cr(500) }, {
  args: { target: "faction", item_id: "credits", quantity: 500 }, details: { treasury_credits: 5412.05 },
})
trader.command(at(0, 56), "spacemolt/prepay_tax", (seen) => { seen.credits -= cr(25) }, { args: { amount: 25 }, details: { paid: 25 } })
trader.mark(at(0, 57))
books.arrive(at(1))

books.note(stationRead(at(1, 5), "aurora", 4, 30), factionStorageRead(at(1, 5), "aurora", { water: 52, steel: 3 }))
miner.command(at(1, 5), "spacemolt_facility/job_list", () => {}, { args: { facility_id: "furnace-1" }, details: { facility_id: "furnace-1", total_jobs: 0, jobs: [] } })
miner.command(at(1, 6), "spacemolt_storage/withdraw", (seen) => { gain(seen.cargo, "steel", 3n) }, {
  args: { source: "faction", item_id: "steel", quantity: 3 },
})
miner.command(at(1, 7), "spacemolt/craft", (seen) => { seen.credits -= cr(1.5); gain(seen.cargo, "steel", -2n); gain(seen.cargo, "module", 1n) }, {
  args: { id: "make-module", quantity: 1 }, details: { recipe_id: "make-module", labor: 1.5, consumed: [{ item_id: "steel", quantity: 2 }], outputs: [{ item_id: "module", quantity: 1 }] },
})
books.arrive(at(1, 7, 30))

miner.command(at(1, 8), "spacemolt_faction_commerce/create_sell_order", () => {}, {
  args: { item_id: "steel", quantity: 5, price_each: 30 },
  details: { order_id: "ask-2", item_id: "steel", quantity: 5, price_each: 30, quantity_filled: 3, quantity_listed: 2, total_earned: 90, listing_fee: 1.5 },
})
miner.assign(at(1, 9), duty("grow-foundry"))
miner.command(at(1, 10), "spacemolt_facility/faction_build", () => {}, {
  args: { facility_type: "smelter" }, details: { facility_id: "smelter-1", facility_type: "smelter", base_id: "foundry" },
})
miner.assign(at(1, 11), duty("lantern-steel", 2))
miner.observe(at(1, 12), () => {}, [
  { name: "exchange_fill", detail: { factionOrder: true, side: "sell", itemId: "steel", quantity: 1, priceEach: 30, baseId: "foundry", orderId: "ask-2" } },
])
miner.command(at(1, 14), "spacemolt_market/cancel_order", () => {}, {
  args: { order_id: "ask-2" }, details: { order_id: "ask-2", faction_order: true, returned_items: { item_id: "steel", quantity: 1 } },
})
miner.observe(at(1, 15), (seen) => { seen.storage = { aurora: { water: 2n } } }, [
  { name: "gift_received", detail: { senderId: "pilot-2", sender: "pilot-2", baseId: "aurora", itemCount: 1, shipCount: 0 } },
])
miner.command(at(1, 16), "spacemolt/pay_bounty", (seen) => { seen.storage = undefined }, {
  args: { source: "faction" }, details: { paid_from: "faction", amount_paid: 40, treasury_credits: 5240.55 },
})
miner.command(at(1, 17), "spacemolt/pay_bounty", (seen) => { seen.credits -= cr(3) }, { args: { source: "self" }, details: { paid_from: "self", amount_paid: 3 } })
books.arrive(at(1, 20))

guard.lose(at(1, 20), (seen) => { seen.cargo = {}; seen.fuel = 0n; seen.credits += cr(200); seen.hull = 100; seen.ship = "scout" }, {
  cause: "pirate", killerId: "raider-2", killerName: "raider-2", shipLost: "hauler", respawnBase: "aurora", cloneCost: 0, insurancePayout: 200,
  wreckId: "wreck-9", wreckSystemId: "system-1", wreckPoiId: "lane-1",
})
guard.command(at(1, 22), "spacemolt_ship/buy_listed_ship", (seen) => { seen.credits -= cr(150); seen.ship = "hauler" }, {
  args: { listing_id: "listing-1" }, details: { price: 150, ship_id: "ship-9", seller: "vega-trader" },
})
guard.command(at(1, 24), "spacemolt/refuel", (seen) => { seen.fuel += 20n }, { args: {}, details: { fuel: 20, cost: 0, faction_fuel: 20, source: "faction_bunker" } })
trader.command(at(1, 30), "spacemolt/buy", (seen) => { seen.credits -= cr(12) }, {
  args: { id: "module", quantity: 1 }, outcome: "ambiguous", requestId: "request-1",
})
trader.resolve(at(1, 35), "spacemolt/buy", "request-1", { item_id: "module", quantity: 1, total_cost: 12, fills: [fill("kestrel", 1, 12)] }, (seen) => { gain(seen.cargo, "module", 1n) })
trader.observe(at(1, 38), (seen) => { seen.credits += cr(8) })
books.note(bunkerRead(at(1, 40), "aurora", 78))
trader.command(at(1, 41), "spacemolt/pay_bounty", () => {}, { args: { source: "faction" }, details: { paid_from: "faction", amount_paid: 7 } })
books.note(treasuryRead(at(1, 43), cr(5233.55)))
books.arrive(at(1, 45))

guard.assign(at(1, 48), duty("carry-freight"))
guard.command(at(1, 50), "spacemolt_shipping/accept", (seen) => { gain(seen.cargo, "plate", 6n) }, {
  args: { shipment_id: "shipment-2" }, details: { shipment_id: "shipment-2", shipper: "vega", reward: 12, items: [{ item_id: "plate", quantity: 6 }] },
})
guard.command(at(1, 58), "spacemolt/travel", (seen) => { seen.fuel -= 8n; seen.base = "borealis"; seen.poi = "borealis" }, { args: { id: "borealis" } })
guard.command(at(2), "spacemolt_shipping/deliver", (seen) => { seen.credits += cr(12); gain(seen.cargo, "plate", -6n) }, {
  args: { shipment_id: "shipment-2" }, details: { shipment_id: "shipment-2", reward: 12 },
})
const unexplainedTreasury = books.note(treasuryRead(at(2), cr(5244.55)))
books.note(stationRead(at(2, 5), "aurora", 4, 55), factionStorageRead(at(2, 5), "aurora", { water: 46, steel: 2 }))
books.arrive(at(2, 6))

books.act({
  kind: "release_prior_cash", atMs: at(2, 10),
  request: { sourceGroupId: unexplainedTreasury, sourceAccountId: "revenue:faction_treasury_unattributed", why: "Guests paid before these books opened" },
})
books.act({ kind: "reclassify_bounties", atMs: at(2, 12), recognizeAtMs: START - TWO_WEEKS, why: "The offences are older than these books" })

recruit.open(at(2, 14))
trader.command(at(2, 15), "spacemolt_transfer/trade_offer", (seen) => { seen.credits += cr(45); gain(seen.cargo, "module", -1n) }, {
  args: { target: "pilot-4", item_id: "module", quantity: 1, price: 45 }, details: { trade_id: "trade-1", target_id: "pilot-4" },
})
recruit.command(at(2, 16), "spacemolt_transfer/trade_accept", (seen) => { seen.credits -= cr(45); gain(seen.cargo, "module", 1n) }, {
  args: { trade_id: "trade-1" }, details: { trade_id: "trade-1", partner_id: "pilot-2" },
})
miner.command(at(1, 55), "spacemolt/travel", (seen) => { seen.fuel -= 2n; seen.base = "foundry"; seen.poi = "foundry" }, { args: { id: "foundry" } })
books.arrive(at(2, 30))

books.act({ kind: "replay", atMs: at(2, 40), targetVersion: 2 })

miner.open(at(3), "1.0.1")
miner.command(at(3, 2), "spacemolt/sell", (seen) => { seen.credits += cr(39); gain(seen.cargo, "module", -1n) }, {
  args: { id: "module", quantity: 1 }, details: { item_id: "module", quantity_sold: 1, total_earned: 40, sales_tax: 1, fills: [fill("vega-trader", 1, 40)] },
})
miner.mark(at(3, 3))
books.note(treasuryRead(at(3, 5), cr(5244.55)))
books.arrive(at(3, 10))

export const world: World = {
  name: "lantern",
  slices: [
    { name: "first-hour", fromMs: START, untilMs: START + HOUR, takenAtMs: at(1, 2) },
    { name: "rows", fromMs: START, untilMs: START + 4 * HOUR, takenAtMs: at(3, 30) },
    { name: "the-rest", fromMs: START + HOUR, untilMs: START + 4 * HOUR, takenAtMs: at(3, 30) },
  ],
  nowMs: at(3, 30),
  windowHours: 4,
  openedAtMs: OPENED,
  orders,
  facilities: { smelter: { costCenti: cr(250), materials: [["steel", 2n]] } },
  actions: books.actions,
}
