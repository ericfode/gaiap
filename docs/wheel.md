# The wheel: does what is left over make the next turn larger?

```mermaid
flowchart LR
  A["Ships, stations, stock"] -- "work" --> B["Received from outsiders"]
  B -- "pay the running costs and<br/>be ready to do the same again" --> S["<b>Left over</b>"]
  S -- "put in" --> C["More ships, stations, stock"] --> A
  S -- "kept" --> K["Credits"]
  O["Outside money"] -.-> C
  X["Savings used up"] -.-> C
```

One turn is one closed stretch of time, `turnMs` of the policy. `gaiap wheel JOURNAL.ndjson POLICY.json` cuts the journal into turns and prints [`gaiap-wheel/1`](formats.md#gaiap-wheel1).

## Four weeks of plates

Lantern mines ore, makes plates and sells them to Vega. [The example](../examples/plates/make.py) starts with two haulers.

| cr | Week 1 | Week 2 | Week 3 | Week 4 |
|---|---:|---:|---:|---:|
| Received for plates | 1,200 | 2,400 | 2,400 | 2,400 |
| Fuel | −400 | −600 | −800 | −800 |
| Fees of the smelter | −100 | −200 | −200 | −200 |
| Ore bought | 0 | −400 | 0 | 0 |
| **Left over** | **700** | **1,200** | **1,400** | **1,400** |
| Put into a hauler | 700 | 700 | 0 | 0 |
| Kept | 0 | 500 | 1,400 | 1,400 |
| More than the week before | | +500 | +200 | 0 |
| of it more ship hours | | +350 | +400 | 0 |
| of it better or worse use | | +150 | −200 | 0 |
| Payback of the last hauler, weeks | | 1.4 | 3.5 | |
| What holds it back | ships | goods (ore) | buyers | buyers |
| Verdict | unknown | turns | turns | stands |
