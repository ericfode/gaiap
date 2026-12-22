import type { Fact, FactAssignment, FactEvent, FactJson, PilotState } from "../packages/accounting/src/index.ts"
import { centiCr, itemQty } from "../packages/domain/src/index.ts"

export const HOUR = 3_600_000
export const START = 500_000 * HOUR
export const GAME_VERSION = "1.0.0"

export const at = (hour: number, minute = 0, second = 0): number => START + hour * HOUR + minute * 60_000 + second * 1000

export const cr = (credits: number): bigint => BigInt(Math.round(credits * 100))

export type Order = {
  readonly id: string
  readonly title: string
  readonly kind: "revenue" | "production" | "investment" | "logistics" | "defense" | "upkeep"
  readonly parent: string | null
  readonly base: string | null
  readonly why: string
  readonly budgetCenti: bigint | null
  readonly budgetPilots: number | null
  readonly assignedPilots: number
  readonly procedure: string
  readonly params: Readonly<Record<string, FactJson>>
  readonly revisions: number
  readonly flows?: Readonly<Record<string, number>>
}

export type Action =
  | { readonly kind: "facts"; readonly atMs: number; readonly facts: readonly Fact[] }
  | { readonly kind: "replay"; readonly atMs: number; readonly targetVersion: number }
  | { readonly kind: "declare_station"; readonly atMs: number; readonly station: Readonly<Record<string, FactJson>> }
  | { readonly kind: "release_prior_cash"; readonly atMs: number; readonly request: Readonly<Record<string, FactJson>> }
  | { readonly kind: "reclassify_bounties"; readonly atMs: number; readonly recognizeAtMs: number; readonly why: string }
  | { readonly kind: "hold_back"; readonly atMs: number; readonly account: string; readonly reserved: bigint; readonly floor: bigint }

export type Slice = {
  readonly name: string
  readonly fromMs: number
  readonly untilMs: number
  readonly takenAtMs: number
}

export type World = {
  readonly name: string
  readonly slices: readonly Slice[]
  readonly nowMs: number
  readonly windowHours: number
  readonly openedAtMs: number
  readonly orders: readonly Order[]
  readonly facilities: Readonly<Record<string, { readonly costCenti: bigint; readonly materials: readonly (readonly [string, bigint])[] }>>
  readonly actions: readonly Action[]
}

export type Seen = {
  credits: bigint
  fuel: bigint
  cargo: Record<string, bigint>
  storage: Record<string, Record<string, bigint>> | undefined
  buyEscrow: bigint | undefined
  sellEscrow: Record<string, Record<string, bigint>> | undefined
  system: string
  poi: string
  base: string | null
  inBattle: boolean
  hull: number
  ship: string
}

type Json = { readonly [key: string]: FactJson }

export type CommandExtra = {
  readonly args?: Json
  readonly details?: Json
  readonly events?: readonly FactEvent[]
  readonly outcome?: "ok" | "refused" | "ambiguous"
  readonly errorCode?: string
  readonly origin?: "procedure" | "reflex" | "desk"
  readonly tick?: number
  readonly requestId?: string
}

export const assignmentOf = (order: Order, root: string, revision = 1): FactAssignment => ({
  orderId: order.id,
  rootOrderId: root,
  orderRevisionId: `${order.id}-r${String(revision)}`,
  procedureKey: order.procedure,
})

export class Pilot {
  readonly seen: Seen
  assignment: FactAssignment | undefined

  constructor(
    private readonly facts: Fact[],
    readonly id: string,
    start: { readonly credits: bigint; readonly fuel: bigint; readonly base: string | null; readonly poi: string; readonly cargo?: Record<string, bigint> },
  ) {
    this.seen = {
      credits: start.credits,
      fuel: start.fuel,
      cargo: { ...start.cargo },
      storage: undefined,
      buyEscrow: undefined,
      sellEscrow: undefined,
      system: "system-1",
      poi: start.poi,
      base: start.base,
      inBattle: false,
      hull: 100,
      ship: "hauler",
    }
  }

  open(atMs: number, serverVersion = GAME_VERSION): void {
    this.facts.push({ kind: "session_opened", serverVersion, ...this.common(atMs) })
  }

  assign(atMs: number, assignment: FactAssignment): void {
    this.assignment = assignment
    this.facts.push({ kind: "assigned", ...this.common(atMs) })
  }

  release(atMs: number, reason: string): void {
    this.facts.push({ kind: "released", reason, ...this.common(atMs) })
    this.assignment = undefined
  }

  observe(atMs: number, change: (seen: Seen) => void = () => {}, events?: readonly FactEvent[]): void {
    change(this.seen)
    this.facts.push({ kind: "observed", ...this.common(atMs), ...(events === undefined ? {} : { events }) })
  }

  lose(atMs: number, change: (seen: Seen) => void, died?: Json): void {
    change(this.seen)
    this.facts.push({ kind: "ship_lost", ...this.common(atMs), ...(died === undefined ? {} : { events: [{ name: "player_died", detail: died }] }) })
  }

  mark(atMs: number): void {
    this.facts.push({ kind: "cycle_marked", ...this.common(atMs) })
  }

  command(atMs: number, name: string, change: (seen: Seen) => void = () => {}, extra: CommandExtra = {}): void {
    const slash = name.indexOf("/")
    change(this.seen)
    this.facts.push({
      kind: "command",
      ...this.common(atMs),
      ...(extra.events === undefined ? {} : { events: extra.events }),
      ...(extra.requestId === undefined ? {} : { requestId: extra.requestId, requestBaseId: this.seen.base }),
      origin: extra.origin ?? "procedure",
      tool: name.slice(0, slash),
      action: name.slice(slash + 1),
      args: extra.args ?? {},
      outcome: extra.outcome ?? "ok",
      ...(extra.errorCode === undefined ? {} : { errorCode: extra.errorCode }),
      tick: extra.tick ?? Math.floor((atMs - START) / 10_000),
      ...(extra.details === undefined ? {} : { details: extra.details }),
    })
  }

  resolve(atMs: number, name: string, requestId: string, details: Json, change: (seen: Seen) => void = () => {}): void {
    const slash = name.indexOf("/")
    change(this.seen)
    this.facts.push({
      kind: "signal",
      ...this.common(atMs),
      signal: "command_resolved",
      detail: {
        requestId,
        requestBaseId: this.seen.base,
        tool: name.slice(0, slash),
        action: name.slice(slash + 1),
        outcome: "acknowledged",
        replyTick: Math.floor((atMs - START) / 10_000),
        details,
      },
    })
  }

  private common(atMs: number): { atMs: number; pilotId: string; assignment?: FactAssignment; state: PilotState } {
    return {
      atMs,
      pilotId: this.id,
      ...(this.assignment === undefined ? {} : { assignment: this.assignment }),
      state: stateOf(this.id, this.seen),
    }
  }
}

export class Books {
  readonly facts: Fact[] = []
  readonly actions: Action[] = []

  arrive(atMs: number): void {
    this.actions.push({ kind: "facts", atMs, facts: this.facts.splice(0) })
  }

  act(action: Action): void {
    if (this.facts.length > 0) throw new Error("facts are still waiting to arrive")
    this.actions.push(action)
  }

  note(...facts: readonly Fact[]): string {
    this.facts.push(...facts)
    return this.lastGroup()
  }

  lastGroup(): string {
    const arrived = this.actions.reduce((total, action) => total + (action.kind === "facts" ? action.facts.length : 0), 0)
    return `postgres:${String(arrived + this.facts.length)}`
  }
}

export const gain = (held: Record<string, bigint>, item: string, quantity: bigint): void => {
  const next = (held[item] ?? 0n) + quantity
  if (next < 0n) throw new Error(`${item} would fall below zero`)
  if (next === 0n) delete held[item]
  else held[item] = next
}

const quantities = (held: Record<string, bigint>) =>
  Object.fromEntries(Object.entries(held).map(([item, quantity]) => [item, itemQty(quantity)]))

const byBase = (held: Record<string, Record<string, bigint>>) =>
  Object.fromEntries(Object.entries(held).map(([base, items]) => [base, quantities(items)]))

const stateOf = (name: string, seen: Seen): PilotState => ({
  name,
  systemId: seen.system,
  poiId: seen.poi,
  baseId: seen.base,
  docked: seen.base !== null,
  inBattle: seen.inBattle,
  creditsCenti: centiCr(seen.credits),
  fuel: itemQty(seen.fuel),
  fuelMax: itemQty(100_000n),
  hull: seen.hull,
  hullMax: 100,
  cargoCapacity: itemQty(100_000n),
  cargo: quantities(seen.cargo),
  ...(seen.storage === undefined ? {} : { storageByBase: byBase(seen.storage) }),
  ...(seen.buyEscrow === undefined ? {} : { buyEscrowCenti: centiCr(seen.buyEscrow) }),
  ...(seen.sellEscrow === undefined ? {} : { sellEscrowByBase: byBase(seen.sellEscrow) }),
  shipClass: seen.ship,
})

export const treasuryRead = (atMs: number, credits: bigint): Fact => ({
  kind: "read",
  atMs,
  tool: "spacemolt_faction",
  action: "info",
  args: {},
  baseId: "aurora",
  reply: { treasury_credits_centi: Number(credits) },
})

export const factionStorageRead = (atMs: number, baseId: string, stock: Record<string, number>): Fact => ({
  kind: "read",
  atMs,
  tool: "spacemolt_storage",
  action: "view",
  args: { target: "faction" },
  baseId,
  reply: { base_id: baseId, items: Object.entries(stock).map(([item, quantity]) => ({ item_id: item, quantity })) },
})

export const bunkerRead = (atMs: number, baseId: string, fuel: number): Fact => ({
  kind: "read",
  atMs,
  tool: "spacemolt",
  action: "get_base",
  args: {},
  baseId,
  reply: { base: { id: baseId, name: baseId, system_id: "system-1" }, faction_fuel_reserve: fuel },
})

export const stationRead = (atMs: number, baseId: string, waterPerHour: number, tourismCredits: number): Fact => ({
  kind: "read",
  atMs,
  tool: "spacemolt",
  action: "get_base",
  args: {},
  baseId,
  reply: {
    base: { id: baseId, name: baseId, system_id: "system-1", market_fee_bps: 0, fuel: 400, max_fuel: 1000 },
    condition: { condition: "operational", satisfaction_pct: 90 },
    power: { supply: 100, current_draw: 40, efficiency: 1, battery_stored: 10, fuel_inputs: [] },
    life_support: {
      supply: 100,
      demand: 40,
      maintenance_cycle_ticks: 360,
      maintenance: [{ item_id: "water", quantity_per_cycle: waterPerHour }],
      starved: [],
    },
    tourism_revenue: tourismCredits,
    facilities: [],
  },
})

type Level = readonly [price: number, quantity: number, standing?: Json]

export type Quote = { readonly item: string; readonly bids: readonly Level[]; readonly asks: readonly Level[] }

export const marketRead = (atMs: number, baseId: string, quotes: readonly Quote[], args: Json = {}): Fact => ({
  kind: "read",
  atMs,
  tool: "spacemolt_market",
  action: "view_market",
  args,
  baseId,
  reply: {
    items: quotes.map((quote) => ({
      item_id: quote.item,
      buy_orders: quote.bids.map(([price, quantity, standing]) => ({ price_each: price, quantity, ...standing })),
      sell_orders: quote.asks.map(([price, quantity, standing]) => ({ price_each: price, quantity, ...standing })),
    })),
  },
})
