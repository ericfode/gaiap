import { readFileSync, readdirSync } from "node:fs"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"
import type { FactJson } from "../packages/accounting/src/index.ts"
import { type CauseSlot, ruleForCommand, ruleForEvent } from "../packages/accounting/src/command-rules.ts"
import { Books, HOUR, type Order, Pilot, START, type Seen, type World, assignmentOf, at, cr, factionStorageRead, gain, marketRead, stationRead, treasuryRead } from "./world.ts"

const RULE_FILES = join(dirname(fileURLToPath(import.meta.url)), "../packages/accounting/src")
const OPENED = START - HOUR
const FEES = ["fee_centi", "fee_cr", "sales_tax", "market_fee", "listing_fee", "tax", "fee"]

const CHANGES: Readonly<Record<CauseSlot, { readonly change: (seen: Seen) => void; readonly item: string; readonly quantity: number }>> = {
  creditsIn: { change: (seen) => { seen.credits += cr(7) }, item: "credits", quantity: 7 },
  creditsOut: { change: (seen) => { seen.credits -= cr(5) }, item: "credits", quantity: 5 },
  itemsIn: { change: (seen) => { gain(seen.cargo, "ore", 3n) }, item: "ore", quantity: 3 },
  itemsOut: { change: (seen) => { gain(seen.cargo, "water", -2n) }, item: "water", quantity: 2 },
  fuelIn: { change: (seen) => { seen.fuel += 2n }, item: "fuel", quantity: 2 },
  fuelOut: { change: (seen) => { seen.fuel -= 1n }, item: "fuel", quantity: 1 },
}
const SLOTS = Object.keys(CHANGES) as readonly CauseSlot[]

const work: Order = {
  id: "try-every-rule", title: "Try every rule", kind: "logistics", parent: null, base: "aurora", why: "Every rule must be seen once",
  budgetCenti: null, budgetPilots: 3, assignedPilots: 3, procedure: "proc:every-rule@1", params: {}, revisions: 1,
}

const MOVING_BURNS = ruleForCommand("spacemolt", "travel").fuelOut

const books = new Books()
const rich = { credits: cr(100_000), fuel: 1_000n, base: "aurora", poi: "aurora", cargo: { water: 1_000n, ore: 100n } }
const sweeper = new Pilot(books.facts, "pilot-1", rich)
const helper = new Pilot(books.facts, "pilot-2", rich)
const drifter = new Pilot(books.facts, "pilot-3", { credits: cr(50), fuel: 20n, base: null, poi: "lane-1" })
let clock = at(0)

const next = (): number => { clock += 10_000; return clock }

const commandNames = (): readonly string[] => [...new Set(readdirSync(RULE_FILES)
  .filter((file) => file.startsWith("command-rules"))
  .flatMap((file) => [...readFileSync(join(RULE_FILES, file), "utf8").matchAll(/"(spacemolt[a-z_]*\/[a-z_]+)":/gu)].map((match) => match[1] ?? "")))].sort()

const split = (name: string): readonly [string, string] => {
  const slash = name.indexOf("/")
  return [name.slice(0, slash), name.slice(slash + 1)]
}

const trySlots = (name: string, args: Readonly<Record<string, FactJson>>, details: Readonly<Record<string, FactJson>> = {}): void => {
  const rule = ruleForCommand(...split(name), args)
  for (const slot of SLOTS) {
    if (rule[slot] === undefined || (rule[slot] === MOVING_BURNS && name !== "spacemolt/travel")) continue
    const { change, item, quantity } = CHANGES[slot]
    sweeper.command(next(), name, change, { args: { ...args, item_id: item, quantity }, details })
  }
}

const tryEvent = (name: string, detail: Readonly<Record<string, FactJson>>): void => {
  const rule = ruleForEvent({ name, detail })
  for (const slot of SLOTS) if (rule?.[slot] !== undefined) sweeper.observe(next(), CHANGES[slot].change, [{ name, detail }])
}

sweeper.open(at(0))
helper.open(at(0))
drifter.open(at(0))
sweeper.assign(at(0), assignmentOf(work, work.id))
helper.assign(at(0), assignmentOf(work, work.id))
drifter.assign(at(0), assignmentOf(work, work.id))
books.note(
  treasuryRead(at(0), cr(50_000)),
  marketRead(at(0), "aurora", [{ item: "water", bids: [[14, 200]], asks: [[15, 300]] }, { item: "ore", bids: [[2, 100]], asks: [[3, 100]] }, { item: "steel", bids: [[30, 100]], asks: [[34, 100]] }]),
)
books.arrive(next())
books.act({
  kind: "declare_station", atMs: next(),
  station: { baseId: "aurora", baseName: "Aurora", systemId: "system-1", bookValueCenti: 1_000_000, dailyRentCenti: 0, why: "Lantern founded Aurora before these books" },
})
books.note(stationRead(next(), "aurora", 4, 0), factionStorageRead(clock, "aurora", { water: 400, steel: 50, ore: 500 }))
books.arrive(next())

const tried = new Set<string>()
for (const name of commandNames()) {
  const rule = JSON.stringify(ruleForCommand(...split(name)))
  if (tried.has(rule)) continue
  tried.add(rule)
  trySlots(name, name.startsWith("spacemolt_storage/") ? { target: "faction" } : {})
}
books.arrive(next())

trySlots("spacemolt/travel", {})
trySlots("spacemolt/unload_passenger", {})
trySlots("spacemolt_storage/deposit", { target: "self" })
trySlots("spacemolt_storage/withdraw", { target: "self" })
trySlots("spacemolt_storage/deposit", { target: "vega-trader" })
trySlots("spacemolt/act_nobody_knows", {})
trySlots("spacemolt/refuel", { target: "pilot-2" }, { source: "ship" })
for (const fee of FEES) {
  sweeper.command(next(), "spacemolt/sell", (seen) => { seen.credits += cr(7); gain(seen.cargo, "water", -1n) }, {
    args: { id: "water", quantity: 1 }, details: { [fee]: fee.endsWith("_centi") ? 50 : 0.5 },
  })
}
tryEvent("mining_yield", {})
tryEvent("crafting_update", {})
tryEvent("mission_completed", {})
tryEvent("gift_received", {})
tryEvent("exchange_fill", { side: "buy" })
tryEvent("exchange_fill", { side: "sell" })
for (const slot of SLOTS) sweeper.observe(next(), CHANGES[slot].change)
books.arrive(next())

sweeper.command(next(), "spacemolt/load_passenger", () => {}, {
  args: { id: "borealis" }, details: { count: 1, total_fare: 8, loaded: [{ destination: "borealis", base_fare: 8, speed_bonus: 4, ticks_remaining: 1980 }] },
})
sweeper.command(next(), "spacemolt/travel", (seen) => { seen.fuel -= 1n; seen.base = null; seen.poi = "lane-1" })
sweeper.command(next(), "spacemolt/dock", (seen) => { seen.credits += cr(11); seen.base = "borealis"; seen.poi = "borealis" }, {
  events: [{ name: "passenger_arrivals", detail: { delivered: 1, fareCollected: 11 } }],
})
sweeper.command(next(), "spacemolt/travel", (seen) => { seen.fuel -= 1n; seen.base = "aurora"; seen.poi = "aurora" })
sweeper.command(next(), "spacemolt/get_something_new", CHANGES.creditsOut.change)
drifter.command(next(), "spacemolt/craft", (seen) => { seen.credits -= cr(2) })
sweeper.command(next(), "spacemolt/sell", (seen) => { seen.credits += cr(20) }, { outcome: "refused", errorCode: "not_docked" })
sweeper.command(next(), "spacemolt_market/create_sell_order", (seen) => { gain(seen.cargo, "water", -10n); seen.sellEscrow = { aurora: { water: 10n } }; seen.credits -= cr(1) }, {
  args: { item_id: "water", quantity: 10, price_each: 15 }, details: { order_id: "ask-1", quantity_filled: 0, quantity_listed: 10, listing_fee: 1 },
})
sweeper.observe(next(), (seen) => { seen.sellEscrow = { aurora: { water: 6n } }; seen.credits += cr(60) }, [
  { name: "exchange_fill", detail: { side: "sell", itemId: "water", quantity: 4, priceEach: 15, baseId: "aurora", orderId: "ask-1" } },
])
sweeper.command(next(), "spacemolt_market/cancel_order", (seen) => { seen.sellEscrow = { aurora: {} }; gain(seen.cargo, "water", 6n) }, { args: { order_id: "ask-1" }, details: { order_id: "ask-1" } })
sweeper.command(next(), "spacemolt_market/create_sell_order", (seen) => { gain(seen.cargo, "water", -9n); seen.sellEscrow = { aurora: { water: 9n } } }, {
  args: { item_id: "water", quantity: 9, price_each: 16 }, details: { order_id: "ask-2", quantity_filled: 0, quantity_listed: 9 },
})
sweeper.command(next(), "spacemolt_market/modify_order", (seen) => { gain(seen.cargo, "water", 4n); seen.sellEscrow = { aurora: { water: 5n } } }, { args: { order_id: "ask-2", new_quantity: 5 }, details: { order_id: "ask-2" } })
sweeper.command(next(), "spacemolt_market/modify_order", (seen) => { gain(seen.cargo, "water", -2n); seen.sellEscrow = { aurora: { water: 7n } }; seen.credits -= cr(1) }, { args: { order_id: "ask-2", new_quantity: 7 }, details: { order_id: "ask-2", listing_fee: 1 } })
sweeper.command(next(), "spacemolt_market/cancel_order", (seen) => { seen.sellEscrow = { aurora: {} }; gain(seen.cargo, "water", 7n) }, { args: { order_id: "ask-2" }, details: { order_id: "ask-2" } })
sweeper.command(next(), "spacemolt/hunt", (seen) => { seen.credits += cr(12) }, { args: { target: "raider-2" }, details: { bounty: 12 } })
sweeper.command(next(), "spacemolt_storage/jettison", (seen) => { gain(seen.cargo, "water", -1n) }, { args: { item_id: "water", quantity: 1 } })
sweeper.command(next(), "spacemolt_salvage/sell", (seen) => { seen.credits += cr(13) }, { details: { wreck_id: "wreck-2" } })
sweeper.command(next(), "spacemolt_ship/buy_listed_ship", (seen) => { seen.credits -= cr(90) }, { args: { listing_id: "listing-2" }, details: { price: 90, ship_id: "ship-2", seller: "vega-trader" } })
sweeper.command(next(), "spacemolt_ship/sell_ship_to_order", (seen) => { seen.credits += cr(97) }, { args: { id: "ship-bid-1", ship_id: "ship-2" }, details: { ship_id: "ship-2", tax: 3 } })
sweeper.command(next(), "spacemolt_ship/sell_ship_to_order", (seen) => { seen.credits += cr(40) }, { args: { id: "ship-bid-2", ship_id: "ship-3" }, details: { ship_id: "ship-3" } })
sweeper.command(next(), "spacemolt/buy", (seen) => { seen.credits -= cr(8); gain(seen.cargo, "cell", 4n) }, { args: { id: "cell", quantity: 4 }, details: { item_id: "cell", quantity: 4, total_cost: 8 } })
sweeper.command(next(), "spacemolt/refuel", (seen) => { gain(seen.cargo, "cell", -4n); seen.fuel += 40n }, { args: { id: "cell", quantity: 4 }, details: { item_id: "cell", cells_used: 4, fuel: 40 } })
books.arrive(next())

sweeper.command(next(), "spacemolt_facility/faction_build", () => {}, { args: { facility_type: "dock" }, details: { facility_id: "dock-1", facility_type: "dock", base_id: "aurora" } })
sweeper.command(next(), "spacemolt_facility/faction_dismantle", () => {}, {
  args: { facility_id: "dock-1" }, details: { facility_id: "dock-1", facility_type: "dock", base_id: "aurora", materials_to_package: [{ item_id: "steel", quantity: 3 }] },
})
sweeper.command(next(), "spacemolt_facility/job_add", () => {}, {
  args: { facility_id: "furnace-1", source: "faction", deliver_to: "faction", quantity: 2 },
  details: { job_id: "job-1", facility_id: "furnace-1", runs: 2, produces: [{ item_id: "steel", quantity: 2 }], escrowed: { inputs: [{ item_id: "ore", quantity: 8 }], labor: 12 } },
})
sweeper.command(next(), "spacemolt_facility/job_cancel", () => {}, {
  args: { job_id: "job-1" }, details: { job_id: "job-1", facility_id: "furnace-1", refunded: { inputs: [{ item_id: "ore", quantity: 8 }], labor: 12 } },
})
sweeper.command(next(), "spacemolt/craft", () => {}, {
  args: { id: "make-steel", quantity: 1, source: "faction", deliver_to: "faction" },
  details: { recipe_id: "make-steel", labor: 6, consumed: [{ item_id: "ore", quantity: 4 }], produced: [{ item_id: "steel", quantity: 2 }] },
})
sweeper.command(next(), "spacemolt_faction_commerce/create_buy_order", () => {}, {
  args: { orders: 2 },
  details: { results: [
    { success: true, order_id: "bid-1", item_id: "water", quantity_filled: 3, total_spent: 45, total_escrowed: 75, listing_fee: 0.3, escrow_refunded: 1 },
    { success: false, order_id: "bid-2", item_id: "ore", quantity_filled: 9, total_spent: 27 },
  ] },
})
books.arrive(next())

helper.command(next(), "spacemolt_storage/withdraw", () => {}, { args: { target: "faction", item_id: "ore", quantity: 10 }, outcome: "ambiguous", requestId: "request-1" })
books.note(factionStorageRead(next(), "aurora", { water: 403, steel: 52, ore: 482 }))
books.arrive(next())
helper.resolve(next(), "spacemolt_storage/withdraw", "request-1", { quantity: 10 }, (seen) => { gain(seen.cargo, "ore", 10n) })
books.arrive(next())

helper.command(next(), "spacemolt/craft", () => {}, { args: { source: "faction", deliver_to: "faction" }, outcome: "ambiguous", requestId: "request-2" })
books.note(factionStorageRead(next(), "aurora", { water: 403, steel: 52, ore: 482, plate: 2 }))
books.arrive(next())
helper.resolve(next(), "spacemolt/craft", "request-2", { consumed: [{ item_id: "scrap", quantity: 8 }], produced: [{ item_id: "plate", quantity: 2 }] })
books.arrive(next())

sweeper.command(next(), "spacemolt_transfer/trade_offer", (seen) => { seen.credits += cr(9); gain(seen.cargo, "water", -1n) }, { args: { target: "pilot-2", item_id: "water", quantity: 1, price: 9 } })
helper.command(next(), "spacemolt_transfer/trade_accept", (seen) => { seen.credits -= cr(9); gain(seen.cargo, "water", 1n) }, { args: { from_player_id: "pilot-1" } })
sweeper.lose(next(), (seen) => { seen.credits += cr(100); seen.cargo = {}; seen.fuel = 10n })
books.arrive(next())
books.note(marketRead(next(), "aurora", [{
  item: "water",
  bids: [[14, 200], [16, 30, { my_quantity: 10 }], [15, 5, { source: "station" }], [17, 1, { truncated: true }]],
  asks: [[18, 40, { faction_tag: "vega" }], [15, 300]],
}], { item_id: "water" }))
books.arrive(next())
books.act({ kind: "hold_back", atMs: next(), account: "asset:faction_treasury", reserved: cr(200), floor: cr(1_000) })
books.act({ kind: "hold_back", atMs: next(), account: "stock:lockbox:aurora:water", reserved: 0n, floor: 40n })

drifter.command(next(), "spacemolt/mine", (seen) => { gain(seen.cargo, "ore", 6n) })
drifter.command(next(), "spacemolt/dock", (seen) => { seen.base = "aurora"; seen.poi = "aurora" })
drifter.command(next(), "spacemolt/accept_mission", (seen) => { gain(seen.cargo, "plate", 5n) }, {
  args: { template_id: "courier-1" }, details: { mission_id: "mission-1", template_id: "courier-1", replacement_cost: 40 },
})
drifter.command(next(), "spacemolt/abandon_mission", (seen) => { gain(seen.cargo, "plate", -5n) }, { args: { id: "mission-1" }, details: { mission_id: "mission-1" } })
drifter.command(next(), "spacemolt/accept_mission", (seen) => { gain(seen.cargo, "plate", 4n) }, {
  args: { template_id: "courier-2" }, details: { mission_id: "mission-2", template_id: "courier-2", replacement_cost: 32 },
})
drifter.command(next(), "spacemolt/complete_mission", (seen) => { gain(seen.cargo, "plate", -4n); seen.credits += cr(30) }, {
  args: { id: "mission-2" }, details: { mission_id: "mission-2", credits_earned: 30 },
})
drifter.command(next(), "spacemolt/buy", (seen) => { seen.credits -= cr(20); gain(seen.cargo, "module", 2n) }, { args: { id: "module", quantity: 2 }, details: { item_id: "module", quantity: 2, total_cost: 20 } })
drifter.command(next(), "spacemolt/install_mod", (seen) => { gain(seen.cargo, "module", -1n) }, { args: { id: "module" }, details: { module_id: "module-1" } })
drifter.command(next(), "spacemolt/install_mod", (seen) => { gain(seen.cargo, "module", -1n) }, { args: { id: "module" }, details: { module_id: "module-2" } })
drifter.command(next(), "spacemolt_salvage/insure", (seen) => { seen.credits -= cr(14) }, { details: { policy_id: "policy-1", premium: 14 } })
drifter.command(next(), "spacemolt_salvage/insure", (seen) => { seen.credits -= cr(8) }, { details: { policy_id: "policy-2", premium: 21, refunded: 13 } })
drifter.command(next(), "spacemolt_ship/switch_ship", (seen) => { gain(seen.cargo, "ore", -6n) }, {
  args: { id: "ship-7" }, details: { active_ship_id: "ship-7", stored_ship_id: "ship-6", cargo_to_storage: [{ item_id: "ore", quantity: 6 }] },
})
drifter.observe(next(), (seen) => { seen.storage = { aurora: { ore: 6n } } })
drifter.command(next(), "spacemolt/buy", (seen) => { seen.credits -= cr(10); gain(seen.cargo, "module", 1n) }, { args: { id: "module", quantity: 1 }, details: { item_id: "module", quantity: 1, total_cost: 10 } })
drifter.command(next(), "spacemolt/install_mod", (seen) => { gain(seen.cargo, "module", -1n) }, { args: { id: "module" }, details: { module_id: "module-3" } })
drifter.command(next(), "spacemolt/buy", (seen) => { seen.credits -= cr(12); gain(seen.cargo, "water", 8n) }, { args: { id: "water", quantity: 8 }, details: { item_id: "water", quantity: 8, total_cost: 12 } })
drifter.command(next(), "spacemolt/undock", (seen) => { seen.base = null; seen.poi = "lane-1" })
drifter.lose(next(), (seen) => { seen.cargo = {}; seen.fuel = 10n; seen.credits += cr(86); seen.base = "aurora"; seen.poi = "aurora" }, {
  cause: "pirate", killerId: "raider-3", killerName: "raider-3", shipLost: "hauler", respawnBase: "aurora", cloneCost: 5, insurancePayout: 0,
  wreckId: "wreck-7", wreckSystemId: "system-1", wreckPoiId: "lane-1",
})
helper.command(next(), "spacemolt_salvage/loot", (seen) => { gain(seen.cargo, "water", 5n); gain(seen.cargo, "module", 1n) }, {
  args: { id: "wreck-7" }, details: { looted: [{ item_id: "water", quantity: 5 }], looted_modules: [{ id: "module-3", type_id: "module" }] },
})
drifter.command(next(), "spacemolt_ship/switch_ship", () => {}, { args: { id: "ship-6" }, details: { active_ship_id: "ship-6", stored_ship_id: "ship-8" } })
drifter.command(next(), "spacemolt_storage/withdraw", (seen) => { gain(seen.cargo, "ore", 2n); seen.storage = { aurora: { ore: 4n } } }, { args: { target: "self", item_id: "ore", quantity: 2 } })
drifter.observe(next(), (seen) => { seen.cargo = {}; seen.poi = "lane-1"; seen.base = null }, [
  { name: "ship_captured", detail: { battleId: "battle-1", captorId: "raider-4", captorKind: "pirate", formerOwnerId: "pilot-3", formerOwnerUsername: "pilot-3", shipClass: "hauler", shipId: "ship-6" } },
])
books.arrive(next())

export const world: World = {
  name: "every-rule",
  slices: [{ name: "rows", booksMs: START, fromMs: START, untilMs: START + 2 * HOUR, takenAtMs: clock, epoch: "" }],
  nowMs: clock,
  windowHours: 2,
  openedAtMs: OPENED,
  orders: [work],
  facilities: { dock: { costCenti: cr(80), materials: [["steel", 5n]] } },
  actions: books.actions,
}
