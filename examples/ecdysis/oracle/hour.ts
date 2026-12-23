import {
  Books, HOUR, type Order, Pilot, START, type World, assignmentOf, at, bunkerRead, cr, factionStorageRead, gain, marketRead, stationRead, treasuryRead,
} from "./world.ts"

const PILOTS = 200
const TURNS = 24
const TURN_MS = HOUR / TURNS
const OPENED = START - HOUR

type Turn = (atMs: number) => void
type Role = { readonly order: string; readonly base: string; readonly turns: (pilot: Pilot, chance: (outOf: number) => number) => Generator<Turn> }

const order = (id: string, title: string, kind: Order["kind"], base: string, why: string, assignedPilots: number): Order => ({
  id, title, kind, base, why, assignedPilots, parent: null, budgetCenti: cr(20_000), budgetPilots: assignedPilots,
  procedure: `proc:${id}@1`, params: {}, revisions: 1,
})

const orders: readonly Order[] = [
  order("mine-ore", "Mine ore at Quarry", "production", "foundry", "Foundry needs ore", PILOTS / 2),
  order("make-steel", "Make steel at Foundry", "production", "foundry", "Steel sells for more than its ore and labor", PILOTS / 8),
  order("trade-water", "Trade water into Aurora", "revenue", "aurora", "Guests at Aurora pay for water", PILOTS / 4),
  order("guard-lanes", "Guard the lanes", "defense", "aurora", "Raiders cost more than guards", PILOTS / 8),
]

const going = (pilot: Pilot, place: string, base: string | null, fuel: bigint): Turn => (atMs) =>
  pilot.command(atMs, "spacemolt/travel", (seen) => { seen.fuel -= fuel; seen.base = base; seen.poi = place }, { args: { id: place } })

const refuelling = (pilot: Pilot, fuel: number): Turn => (atMs) =>
  pilot.command(atMs, "spacemolt/refuel", (seen) => { seen.credits -= cr(fuel * 2); seen.fuel += BigInt(fuel) }, {
    args: { quantity: fuel }, details: { fuel, cost: fuel * 2, source: "station" },
  })

const mining: Role = {
  order: "mine-ore", base: "foundry",
  * turns(pilot, chance) {
    for (;;) {
      yield going(pilot, "quarry", null, 3n)
      let load = 0n
      for (let shot = 0; shot < 4; shot += 1) {
        const ore = BigInt(4 + chance(5))
        load += ore
        yield (atMs) => pilot.command(atMs, "spacemolt/mine", (seen) => gain(seen.cargo, "ore", ore))
      }
      yield going(pilot, "foundry", "foundry", 3n)
      yield (atMs) => pilot.command(atMs, "spacemolt_storage/deposit", (seen) => gain(seen.cargo, "ore", -load), { args: { target: "faction", item_id: "ore", quantity: Number(load) } })
      yield refuelling(pilot, 6)
      yield (atMs) => pilot.mark(atMs)
    }
  },
}

const smelting: Role = {
  order: "make-steel", base: "foundry",
  * turns(pilot, chance) {
    for (let job = 1; ; job += 1) {
      const runs = 1 + chance(3)
      const id = `${pilot.id}-job-${String(job)}`
      yield (atMs) => pilot.command(atMs, "spacemolt_facility/job_add", () => {}, {
        args: { facility_id: "furnace-1", source: "faction", deliver_to: "faction", quantity: runs },
        details: { job_id: id, facility_id: "furnace-1", runs, produces: [{ item_id: "steel", quantity: 2 }], escrowed: { inputs: [{ item_id: "ore", quantity: runs * 4 }], labor: runs * 6 } },
      })
      yield (atMs) => pilot.command(atMs, "spacemolt/get_status")
      const outputs = [{ itemId: "steel", quantity: runs * 2 }]
      yield (atMs) => pilot.observe(atMs, () => {}, [{ name: "crafting_update", detail: { storage: "faction", outputs, jobs: [{ jobId: id, storage: "faction", completed: true, outputs }] } }])
      yield (atMs) => pilot.mark(atMs)
    }
  },
}

const trading: Role = {
  order: "trade-water", base: "borealis",
  * turns(pilot, chance) {
    for (;;) {
      const bought = 10 + chance(10)
      const price = 9 + chance(3)
      const sold = 4 + chance(4)
      yield (atMs) => pilot.command(atMs, "spacemolt/buy", (seen) => { seen.credits -= cr(bought * price); gain(seen.cargo, "water", BigInt(bought)) }, {
        args: { id: "water", quantity: bought }, details: { item_id: "water", quantity: bought, total_cost: bought * price },
      })
      yield going(pilot, "aurora", "aurora", 4n)
      yield (atMs) => pilot.command(atMs, "spacemolt/sell", (seen) => { seen.credits += cr(sold * 14 - 1); gain(seen.cargo, "water", BigInt(-sold)) }, {
        args: { id: "water", quantity: sold }, details: { item_id: "water", quantity_sold: sold, total_earned: sold * 14, sales_tax: 1 },
      })
      yield (atMs) => pilot.command(atMs, "spacemolt_storage/deposit", (seen) => gain(seen.cargo, "water", BigInt(sold - bought)), { args: { target: "faction", item_id: "water", quantity: bought - sold } })
      if (chance(4) === 0) yield (atMs) => pilot.observe(atMs, (seen) => { seen.credits += cr(1 + chance(9)) })
      yield going(pilot, "borealis", "borealis", 4n)
      yield refuelling(pilot, 8)
      yield (atMs) => pilot.mark(atMs)
    }
  },
}

const guarding: Role = {
  order: "guard-lanes", base: "aurora",
  * turns(pilot, chance) {
    for (;;) {
      yield going(pilot, "lane-1", null, 2n)
      for (let raid = 0; raid < 3; raid += 1) {
        const bounty = chance(3) * 20
        yield (atMs) => pilot.command(atMs, "spacemolt/attack", (seen) => { seen.fuel -= 1n; seen.credits += cr(bounty); gain(seen.cargo, "round", -2n) }, { args: { target: "raider-1" }, details: { bounty } })
      }
      if (chance(12) === 0) {
        yield (atMs) => pilot.lose(atMs, (seen) => { seen.cargo = {}; seen.fuel = 0n; seen.credits += cr(200); seen.base = "aurora"; seen.poi = "aurora" })
        yield (atMs) => pilot.command(atMs, "spacemolt/buy", (seen) => { seen.credits -= cr(100); gain(seen.cargo, "round", 50n) }, { args: { id: "round", quantity: 50 }, details: { item_id: "round", quantity: 50, total_cost: 100 } })
      } else yield going(pilot, "aurora", "aurora", 2n)
      yield refuelling(pilot, 10)
      yield (atMs) => pilot.mark(atMs)
    }
  },
}

const roleOf = (index: number): Role => {
  const seat = index % 8
  return seat < 4 ? mining : seat < 5 ? smelting : seat < 7 ? trading : guarding
}

const dice = (seed: number) => {
  let state = seed
  return (outOf: number): number => {
    state = (state * 48_271) % 2_147_483_647
    return state % outOf
  }
}

const books = new Books()
books.note(
  treasuryRead(at(0), cr(100_000)),
  marketRead(at(0), "aurora", [{ item: "water", bids: [[14, 5_000]], asks: [[15, 5_000]] }]),
  marketRead(at(0), "foundry", [{ item: "steel", bids: [[30, 5_000]], asks: [[34, 5_000]] }, { item: "ore", bids: [[2, 9_000]], asks: [[3, 9_000]] }]),
  bunkerRead(at(0), "aurora", 5_000),
  stationRead(at(0), "aurora", 4, 0),
  factionStorageRead(at(0), "aurora", { water: 900 }),
  factionStorageRead(at(0), "foundry", { ore: 2_000, steel: 100 }),
)
const crews = Array.from({ length: PILOTS }, (_, index) => {
  const role = roleOf(index)
  const cargo = role === guarding ? { round: 200n } : {}
  const pilot = new Pilot(books.facts, `pilot-${String(index + 1)}`, { credits: cr(2_000), fuel: 100n, base: role.base, poi: role.base, cargo })
  const work = orders.find((candidate) => candidate.id === role.order)
  if (work === undefined) throw new Error(`no order ${role.order}`)
  pilot.open(at(0))
  pilot.assign(at(0), assignmentOf(work, work.id))
  return role.turns(pilot, dice(index + 1))
})
books.arrive(at(0, 0, 1))
for (let turn = 0; turn < TURNS; turn += 1) {
  for (const [index, crew] of crews.entries()) {
    const atMs = START + turn * TURN_MS + 2_000 + index * 700
    crew.next().value?.(atMs)
    if (index % 100 === 99) books.arrive(atMs)
  }
}

export const world: World = {
  name: "hour",
  slices: [{ name: "rows", fromMs: START, untilMs: START + HOUR, takenAtMs: START + HOUR }],
  nowMs: START + HOUR,
  windowHours: 1,
  openedAtMs: OPENED,
  orders,
  facilities: {},
  actions: books.actions,
}
