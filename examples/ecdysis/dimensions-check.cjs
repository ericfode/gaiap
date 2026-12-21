const assert = require("node:assert/strict")
const { readFileSync } = require("node:fs")
const { join } = require("node:path")
const { test } = require("node:test")
const { PGlite } = require("@electric-sql/pglite")

const read = file => readFileSync(join(__dirname, file), "utf8")
const rows = file => read(file).trim().split("\n").map(JSON.parse)

const dimensions = async (db, from = 0, until = 400) => {
  const sql = "SELECT * FROM pg_temp.export_dimensions('cooperative', 'books', $1, $2)"
  const result = await db.query(sql, [from, until])
  return result.rows.map(row => JSON.parse(row.export_dimensions))
}

const changed = async (db, edit, check) => {
  await db.exec("BEGIN")
  try {
    await db.exec(edit)
    await check()
  } finally {
    await db.exec("ROLLBACK")
  }
}

test("private work aliases", async t => {
  const db = new PGlite()
  t.after(() => db.close())
  for (const file of ["fixture.sql", "export.sql", "aliases.sql", "dimensions.sql", "dimensions-fixture.sql"]) {
    await db.exec(read(file))
  }
  const expected = rows("dimensions.ndjson")

  await t.test("covers each ledger leg exactly once and preserves unknown attribution", async () => {
    const groups = rows("export.ndjson")
    const keys = groups.flatMap(g => g.legs.map(l => [g.id, l.unit, l.line]))
    const actual = await dimensions(db)
    assert.deepEqual(actual.map(d => [d.entry, d.unit, d.line]), keys)
    assert.deepEqual(actual, expected)
    assert.deepEqual(await dimensions(db), actual)
    assert.equal(groups[1].revision, 2)
    assert.equal(actual[4].revision, 1)
    assert.deepEqual(actual[6], {
      entry: "deposit", unit: "cr", line: 0, work: null, revision: null, pilot: null, site: null, procedure: null
    })
    assert.deepEqual(await dimensions(db, 100, 300), actual.slice(0, 8))
    assert.deepEqual(await dimensions(db, 300, 400), actual.slice(8))
  })

  await t.test("keeps attribution independent for legs with the same line in different units", async () => {
    const edit = "UPDATE postings SET order_id = 'o2', order_revision_id = 'r2', pilot_id = NULL, procedure_key = NULL WHERE group_id = 'water' AND line_no = 0 AND unit = 'item:water'"
    await changed(db, edit, async () => {
      const actual = await dimensions(db)
      assert.deepEqual(actual[0], expected[0])
      assert.deepEqual(actual[2], { ...expected[2], work: "build", pilot: null, procedure: null })
      assert.deepEqual(actual[3], expected[3])
    })
  })

  await t.test("resolves revised orders using the complete order and revision pair", async () => {
    const edit = "INSERT INTO publish_work_revisions VALUES ('o1','r3',3); UPDATE postings SET order_revision_id = 'r3' WHERE group_id = 'amended'"
    await changed(db, edit, async () => {
      const actual = await dimensions(db)
      assert.deepEqual(actual.map(row => row.revision), [1, 1, 1, 1, 3, 3, null, null, 1, 1])
    })
  })

  await t.test("uses the unit alias from the ledger", async () => {
    await changed(db, "UPDATE postings SET unit = 'usd' WHERE unit = 'item:water'", async () => {
      const actual = await dimensions(db)
      assert.deepEqual(actual[2], { ...expected[2], unit: "micro_usd" })
    })
  })

  const failures = {
    "missing order": "UPDATE postings SET order_id = NULL WHERE group_id = 'water'",
    "missing order revision": "UPDATE postings SET order_revision_id = NULL WHERE group_id = 'water'",
    "revision from another order": "UPDATE postings SET order_revision_id = 'r2' WHERE group_id = 'water'",
    "unmapped revision": "DELETE FROM publish_work_revisions WHERE order_id = 'o1'",
    "unmapped work": "DELETE FROM publish_dimensions WHERE kind = 'work'",
    "unmapped pilot": "DELETE FROM publish_dimensions WHERE kind = 'pilot'",
    "unmapped site": "DELETE FROM publish_dimensions WHERE kind = 'site'",
    "unmapped procedure": "DELETE FROM publish_dimensions WHERE kind = 'procedure'"
  }
  for (const [name, edit] of Object.entries(failures)) {
    await t.test(name, () => changed(db, edit, () =>
      assert.rejects(dimensions(db), /Missing or inconsistent leg attribution/)))
  }

  await t.test("retains the underlying ledger checks", () =>
    changed(db, "UPDATE postings SET delta_scaled = 5 WHERE group_id = 'held' AND line_no = 0", () =>
      assert.rejects(dimensions(db), /Unmapped, ambiguous or unbalanced entry/)))

  await t.test("rejects alias collisions and malformed values", async () => {
    await assert.rejects(db.exec("INSERT INTO publish_dimensions VALUES ('pilot','p2','ace')"), /unique/)
    await assert.rejects(db.exec("INSERT INTO publish_dimensions VALUES ('site','b2','site:unsafe')"), /check constraint/)
    await assert.rejects(db.exec("INSERT INTO publish_work_revisions VALUES ('o1','r3',1)"), /unique/)
    await assert.rejects(db.exec("INSERT INTO publish_work_revisions VALUES ('o2','r3',0)"), /check constraint/)
  })
})
