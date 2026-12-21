const assert = require("node:assert/strict")
const { readFileSync } = require("node:fs")
const { join } = require("node:path")
const { test } = require("node:test")
const { PGlite } = require("@electric-sql/pglite")

const read = file => readFileSync(join(__dirname, file), "utf8")

const extract = async (db, from = 0, until = 400) => {
  const query = "SELECT * FROM pg_temp.export_ledger('cooperative', 'books', $1, $2)"
  const { rows } = await db.query(query, [from, until])
  return rows.map(row => JSON.parse(row.export_ledger))
}

const withChange = async (db, change, check) => {
  await db.exec("BEGIN")
  try {
    await db.exec(change)
    await check()
  } finally {
    await db.exec("ROLLBACK")
  }
}

test("Ecdysis export", async t => {
  const db = new PGlite()
  t.after(() => db.close())
  for (const file of ["fixture.sql", "export.sql", "aliases.sql"]) await db.exec(read(file))

  await t.test("replays the signed, aliased journal without moving cash on correction", async () => {
    const expected = read("export.ndjson").trim().split("\n").map(JSON.parse)
    assert.deepEqual(await extract(db), expected)
    const entries = await extract(db)
    assert.deepEqual(entries, expected)
    const cash = entries.flatMap(e => e.legs).filter(l => l.account === "asset:cash")
    assert.equal(cash.reduce((n, l) => n + BigInt(l.delta), 0n), -9200n)
    assert.deepEqual(entries[0].evidence, ["receipt-a"])
    assert.equal(entries[1].corrects, "purchase")
    assert.equal(entries[1].admittedMs, "451")
    assert.equal(entries[2].observedMs, null)
    assert.equal(entries[2].admittedMs, null)
    assert.equal(entries[3].legs[0].clears, "deposit:1")
    assert.deepEqual(await extract(db, 100, 200), entries.slice(0, 2))
    assert.deepEqual(await extract(db, 200, 400), entries.slice(2))
    await assert.rejects(extract(db, 200, 200), /Invalid scope/)
  })

  await t.test("keeps exact amounts beyond the JSON safe integer range", async () => {
    const edit = "UPDATE postings SET delta_scaled = CASE WHEN line_no = 0 THEN 9007199254740993 ELSE -9007199254740993 END WHERE group_id = 'water' AND unit = 'cr'"
    await withChange(db, edit, async () => {
      const [entry] = await extract(db)
      assert.deepEqual(entry.legs.slice(0, 2).map(l => l.delta), ["9007199254740993", "-9007199254740993"])
    })
  })

  const next = `
    INSERT INTO publish_groups VALUES (100, 'again', 'correction-2', 480, 481);
    INSERT INTO postings (group_id, at_ms, epoch_id, unit, line_no, account_id, delta_scaled, basis,
                          event_id, interpretation_version, correction_of_group_id)
    SELECT 'again', at_ms, epoch_id, unit, line_no, account_id, delta_scaled, basis, event_id, 5, 'water'
    FROM postings WHERE group_id = 'amended';
  `
  await t.test("chains successive deltas across source versions without postings", async () => {
    await withChange(db, next, async () => {
      const rows = await extract(db)
      const amendment = rows.find(row => row.id === "correction-2")
      assert.equal(amendment.corrects, "correction")
      assert.equal(amendment.revision, 3)
    })
  })
  await t.test("begins every unchanged source group at ledger revision one", async () => {
    await withChange(db, "UPDATE postings SET interpretation_version = 3 WHERE group_id = 'held'", async () => {
      const rows = await extract(db)
      assert.equal(rows.find(row => row.id === "deposit").revision, 1)
    })
  })

  const invalid = {
    "conflicting source versions": next + "UPDATE postings SET interpretation_version = 2 WHERE group_id = 'again'",
    "multiple epochs": "INSERT INTO publish_names VALUES ('epoch', 'other', 'season-2'); UPDATE postings SET epoch_id = 'other' WHERE group_id IN ('water','amended')",
    "amounts offset only across units": "UPDATE postings SET delta_scaled = CASE WHEN unit = 'cr' THEN -9999 ELSE -11 END WHERE group_id = 'water' AND line_no = 1",
    "unmapped account": "DELETE FROM publish_names WHERE private_id = 'wallet'",
    "missing group alias": "DELETE FROM publish_groups WHERE public_id = 'resolution'",
    "unmapped evidence": "DELETE FROM publish_evidence WHERE event_id = 'invoice'",
    "reused evidence ID at a different time": "UPDATE postings SET event_id = 'invoice' WHERE group_id = 'held'",
    "unknown epoch": "UPDATE postings SET epoch_id = NULL WHERE group_id = 'held'",
    "mixed revisions": "UPDATE postings SET interpretation_version = 2 WHERE group_id = 'water' AND line_no = 1",
    "mixed correction links": "UPDATE postings SET correction_of_group_id = NULL WHERE group_id = 'amended' AND line_no = 1",
    "unresolved correction": "UPDATE postings SET correction_of_group_id = 'missing' WHERE group_id = 'amended'",
    "unsupported unit": "UPDATE postings SET unit = 'unspecified' WHERE unit = 'item:water'",
    "unresolved suspense": "DELETE FROM suspense_roots"
  }
  for (const [name, edit] of Object.entries(invalid)) {
    await t.test(name, () => withChange(db, edit, () =>
      assert.rejects(extract(db), /Unmapped, ambiguous or unbalanced entry/)))
  }
})
