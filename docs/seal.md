# Seal a journal, show parts of it

```sh
gaiap seal journal.ndjson week-1.policy.json --secret lantern.secret > week-1.seal.json
gaiap seal journal.ndjson policy.json --secret lantern.secret --statement statement.json --prior week-1.seal.json > seal.json
gaiap seal --check seal.json --statement statement.json --prior week-1.seal.json
```

```sh
gaiap seal vega.journal.ndjson vega.policy.json --secret vega.secret > vega.seal.json
gaiap seal --disclose --face vega --from journal.ndjson --seal seal.json --secret lantern.secret > vega-sees.json
gaiap seal --disclose --face lantern --from vega.journal.ndjson --seal vega.seal.json --secret vega.secret > vega-shows.json
gaiap seal --match vega-sees.json vega-shows.json > vega.match.json
```

```sh
gaiap seal kestrel.journal.ndjson kestrel.policy.json --secret kestrel.secret > kestrel.seal.json
gaiap seal --disclose --face kestrel --parties --from journal.ndjson --seal seal.json --secret lantern.secret > kestrel-sees.json
gaiap seal --disclose --face lantern --parties --from kestrel.journal.ndjson --seal kestrel.seal.json --secret kestrel.secret > kestrel-shows.json
gaiap seal --match kestrel-sees.json kestrel-shows.json > kestrel.match.json
```

```sh
gaiap seal --disclose --line "cr|asset/cash" --line "cr|asset/loans" --from journal.ndjson --seal seal.json --secret lantern.secret > lender-sees.json
gaiap seal --check lender-sees.json --seal seal.json
```

```sh
gaiap seal --draw seal.json --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557 > draw.json
gaiap seal --disclose --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557 \
  --from journal.ndjson --seal seal.json --secret lantern.secret > auditor-sees.json
gaiap seal --check auditor-sees.json --seal seal.json --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557
```

```sh
gaiap seal --draw seal.json --by "cr|revenue/sales" --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557 > draw-sales.json
gaiap seal --disclose --by "cr|revenue/sales" --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557 \
  --from journal.ndjson --seal seal.json --secret lantern.secret > auditor-sales.json
gaiap seal --check auditor-sales.json --seal seal.json --by "cr|revenue/sales" --share 1/4 --confidence 4/5 \
  --beacon 57ffdb61e1e11a260568022201ca52bad355d8dcfdab2cab4fb5e8c904cf0557
```
