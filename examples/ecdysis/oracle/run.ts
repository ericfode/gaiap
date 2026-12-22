import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"
import { type FacilityBuildLedgerSpec, encodeFact } from "../packages/accounting/src/index.ts"
import { reclassifyDetentionBounties } from "../packages/api/src/bounty-reclassify-config.ts"
import { decodeReclassifyPriorCashInput, reclassifyPriorCashConfig } from "../packages/api/src/prior-cash-config.ts"
import { queryFinancialReport } from "../packages/api/src/queries-financial.ts"
import { queryHistoricalReports } from "../packages/api/src/queries-historical-reports.ts"
import { queryOrderDetail } from "../packages/api/src/queries-order-detail.ts"
import { queryOrderEconomicsByOrderId } from "../packages/api/src/queries-order-economics.ts"
import { buildQueryWindow } from "../packages/api/src/queries-shared.ts"
import { loadSupplyReplenishmentInputs } from "../packages/api/src/queries-supply-inputs.ts"
import { querySupplyReport } from "../packages/api/src/queries-supply.ts"
import { queryFleetWealth } from "../packages/api/src/queries-wealth.ts"
import { decodeUpsertOwnedStationInput } from "../packages/api/src/station-config-decoders.ts"
import { upsertOwnedStationConfig } from "../packages/api/src/station-config.ts"
import { type ApiContext, type CallerIdentity, createNoopHolderDesk, toJsonSafe } from "../packages/api/src/types.ts"
import { createBrain } from "../packages/brain/src/brain.ts"
import { itemQty } from "../packages/domain/src/index.ts"
import { openPGliteStore } from "../packages/store/src/driver-pglite.ts"
import { type StoreHandle, appendGameFacts, createGameFactPricing, replayFactInterpretations } from "../packages/store/src/index.ts"
import { type Action, GAME_VERSION, HOUR, type Order, type Slice, type World } from "./world.ts"

const DAY = 24 * HOUR
const HERE = dirname(fileURLToPath(import.meta.url))
const LEADER: CallerIdentity = { actor: "lantern-leader", actorRole: "operator", authority: "operator" }

type Refusable<T> = { readonly ok: true; readonly value: T } | { readonly ok: false; readonly error: { readonly message: string } }

export const runWorld = async (world: World, outDir: string): Promise<void> => {
  const store = await openWorldStore(world)
  try {
    const target = join(outDir, world.name)
    mkdirSync(target, { recursive: true })
    await playWorld(store, world, async (slice) => {
      const rows = await exportRows(store, slice)
      writeFileSync(join(target, `${slice.name}.ndjson`), `${rows.join("\n")}\n`)
      console.log(`${world.name}/${slice.name}: ${String(rows.length)} rows`)
    })
    writeFileSync(join(target, "reports.json"), `${JSON.stringify(await reportsOf(store, world), null, 1)}\n`)
  } finally {
    await store.close()
  }
}

const accepted = <T>(answer: Refusable<T>): T => {
  if (!answer.ok) throw new Error(answer.error.message)
  return answer.value
}

const openWorldStore = async (world: World): Promise<StoreHandle> => {
  const store = await openPGliteStore({
    schemaPath: join(HERE, "../design/schema.sql"),
    ensureDaysStartMs: world.openedAtMs,
    ensureDaysCount: Math.ceil((world.nowMs + DAY - world.openedAtMs) / DAY) + 1,
  })
  await store.query("UPDATE game_fact_stream SET ready = TRUE WHERE singleton")
  await store.query("INSERT INTO journal_cursors (journal_key, segment, byte_offset, line_no, updated_at_ms) VALUES ('holder', 'postgres', 0, 0, $1)", [world.openedAtMs])
  await store.query(
    "INSERT INTO game_epochs (epoch_id, game_version, catalog_sha, fake_parity_status, started_at_ms) VALUES ($1, $2, 'catalog-1', 'verified', $3)",
    [`epoch:${GAME_VERSION}:${String(world.openedAtMs)}`, GAME_VERSION, world.openedAtMs],
  )
  for (const order of world.orders) await insertOrder(store, world, order)
  return store
}

const rootOf = (world: World, order: Order): string => {
  const parent = world.orders.find((candidate) => candidate.id === order.parent)
  return parent === undefined ? order.id : rootOf(world, parent)
}

const insertOrder = async (store: StoreHandle, world: World, order: Order): Promise<void> => {
  const claim = order.parent === null ? { claim: order.why, kill_when: "the claim fails" } : null
  await store.query(
    `INSERT INTO procedures (procedure_key, name, version, tier, status, source_sha, created_at_ms)
     VALUES ($1, $1, 1, 1, 'promoted', 'source-1', $2) ON CONFLICT DO NOTHING`,
    [order.procedure, world.openedAtMs],
  )
  await store.query(
    `INSERT INTO orders (order_id, root_order_id, parent_order_id, title, kind, status, authority, target_base_id,
       continuation_claim_json, budget_pilots, budget_cr_scaled, given_by, given_why, given_at_ms)
     VALUES ($1, $2, $3, $4, $5, 'active', 'fleet', $6, $7, $8, $9, 'lantern-leader', $10, $11)`,
    [
      order.id, rootOf(world, order), order.parent, order.title, order.kind, order.base,
      claim === null ? null : JSON.stringify(claim), order.budgetPilots,
      order.budgetCenti === null ? null : order.budgetCenti.toString(), order.why, world.openedAtMs,
    ],
  )
  await store.query("UPDATE order_envelopes SET assigned_pilots = $2 WHERE order_id = $1", [order.id, order.assignedPilots])
  for (let revision = 1; revision <= order.revisions; revision += 1) {
    const current = revision === order.revisions
    await store.query(
      `INSERT INTO order_revisions (order_revision_id, order_id, epoch_id, revision_num, parent_revision_id, procedure_key,
         params_json, spec_json, status, stage, created_by, created_why, created_at_ms, activated_at_ms, ended_at_ms)
       VALUES ($1, $2, $3, $4, $5, $6, $7, '{}', $8, 'fleet', 'lantern-leader', $9, $10, $10, $11)`,
      [
        `${order.id}-r${String(revision)}`, order.id, `epoch:${GAME_VERSION}:${String(world.openedAtMs)}`, revision,
        revision === 1 ? null : `${order.id}-r${String(revision - 1)}`, order.procedure, JSON.stringify(order.params),
        current ? "incumbent" : "retired", order.why, world.openedAtMs + (revision - 1) * 60_000,
        current ? null : world.openedAtMs + revision * 60_000,
      ],
    )
  }
}

const playWorld = async (store: StoreHandle, world: World, take: (slice: Slice) => Promise<void>): Promise<void> => {
  const waiting = world.slices.toSorted((one, other) => one.takenAtMs - other.takenAtMs)
  const takeUntil = async (ms: number): Promise<void> => {
    while (waiting[0] !== undefined && waiting[0].takenAtMs < ms) await take(waiting.shift() as Slice)
  }
  let clock = world.openedAtMs
  let batch = 0
  let control = 0
  const facilityBuildSpec = (type: string): FacilityBuildLedgerSpec | undefined => {
    const facility = world.facilities[type]
    return facility === undefined ? undefined : {
      buildCostCenti: facility.costCenti,
      buildMaterials: facility.materials.map(([itemId, qty]) => ({ itemId, qty: itemQty(qty) })),
    } as FacilityBuildLedgerSpec
  }
  const brain = createBrain(store, () => clock, true, (cause) => { throw cause }, facilityBuildSpec)
  const ctx = contextOf(store, () => clock, () => { control += 1; return String(control) })
  for (const action of world.actions) {
    if (action.atMs < clock) throw new Error(`${world.name} goes back in time at ${String(action.atMs)}`)
    await takeUntil(action.atMs)
    clock = action.atMs
    if (action.kind === "facts") {
      batch += 1
      const last = await appendGameFacts(store, `00000000-0000-4000-8000-${String(batch).padStart(12, "0")}`, action.facts.map(encodeFact))
      await store.query("UPDATE game_facts SET received_at_ms = $1 WHERE seq > $2 AND seq <= $3", [clock, last - action.facts.length, last])
      await settle(brain)
    } else await applyControl(ctx, store, action, facilityBuildSpec)
  }
  await takeUntil(Infinity)
}

const settle = async (brain: ReturnType<typeof createBrain>): Promise<void> => {
  for (let turn = 0; turn < 100; turn += 1) {
    const report = await brain.step()
    if (report.rejectedLines > 0) throw new Error("the books rejected an invented fact")
    if (!report.hasMore) return
  }
  throw new Error("the books did not settle")
}

const contextOf = (store: StoreHandle, clock: () => number, idGenerator: () => string): ApiContext =>
  ({ store, clock, idGenerator, holderDesk: createNoopHolderDesk(clock) })

const applyControl = async (
  ctx: ApiContext,
  store: StoreHandle,
  action: Exclude<Action, { readonly kind: "facts" }>,
  facilityBuildSpec: (type: string) => FacilityBuildLedgerSpec | undefined,
): Promise<void> => {
  if (action.kind === "declare_station") accepted(await upsertOwnedStationConfig(ctx, LEADER, accepted(decodeUpsertOwnedStationInput(action.station))))
  else if (action.kind === "release_prior_cash") accepted(await reclassifyPriorCashConfig(ctx, LEADER, accepted(decodeReclassifyPriorCashInput(action.request))))
  else if (action.kind === "reclassify_bounties") accepted(await reclassifyDetentionBounties(ctx, LEADER, { recognizeAtMs: action.recognizeAtMs, why: action.why }))
  else if (action.kind === "hold_back") {
    await store.query("UPDATE accounts SET survival_floor_scaled = $2, reserved_out_scaled = $3 WHERE account_id = $1", [
      action.account, action.floor.toString(), action.reserved.toString(),
    ])
  } else {
    const pricing = await createGameFactPricing(store, { facilityBuildSpec })(action.atMs)
    await replayFactInterpretations(store, { pricing, targetVersion: action.targetVersion, nowMs: action.atMs })
  }
}

const exportRows = async (store: StoreHandle, slice: Slice): Promise<readonly string[]> => {
  await store.query(
    `SELECT set_config('gaiap.epoch', $1, false), set_config('gaiap.books_ms', $2, false), set_config('gaiap.from_ms', $3, false),
       set_config('gaiap.until_ms', $4, false)`,
    [slice.epoch, String(slice.booksMs), String(slice.fromMs), String(slice.untilMs)],
  )
  const lines: string[] = []
  for (const statement of readFileSync(join(HERE, "rows.sql"), "utf8").split(/;\n\n/u)) {
    const { rows } = await store.query<{ readonly line?: string }>(statement)
    for (const row of rows) if (row.line !== undefined) lines.push(row.line)
  }
  return lines.map((line) => line.replace(/("snapshot_ms":")[0-9]+"/u, `$1${String(slice.takenAtMs)}"`))
}

const reportsOf = async (store: StoreHandle, world: World): Promise<unknown> => {
  const ctx = contextOf(store, () => world.nowMs, () => "report")
  const window = buildQueryWindow(world.nowMs, world.windowHours)
  const { trialBalance, disclosures, ...statements } = await queryFinancialReport(store, window)
  const supply = await querySupplyReport(ctx, window)
  const { replenishmentInput } = await loadSupplyReplenishmentInputs(ctx, window)
  return toJsonSafe({
    window,
    trial_balance: trialBalance,
    statements: { ...statements, disclosures: disclosures.length },
    order_economics: Object.fromEntries(await queryOrderEconomicsByOrderId(store, window)),
    order_accounts: Object.fromEntries(await Promise.all(world.orders.map(async (order) => [order.id, await orderAccounts(ctx, world, order.id)]))),
    supply_flows: replenishmentInput.activeEdges,
    supply_targets: supply.targets,
    supply_summary: supply.summary,
    wealth: await queryFleetWealth(ctx, world.windowHours),
    history: await queryHistoricalReports(store, window),
  })
}

const orderAccounts = async (ctx: ApiContext, world: World, orderId: string): Promise<unknown> => {
  const accounting = (await queryOrderDetail(ctx, orderId, world.windowHours))?.accounting
  if (accounting === undefined || accounting === null) return null
  const { recentPostings, ...accounts } = accounting
  return { ...accounts, recent_postings: recentPostings.length }
}

const [worldName, outDir] = process.argv.slice(2)
if (worldName === undefined || outDir === undefined) throw new Error("usage: run.ts WORLD OUT_DIR")
const { world } = await import(`./${worldName}.ts`) as { readonly world: World }
await runWorld(world, outDir)
