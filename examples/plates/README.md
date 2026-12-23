# Four weeks of plates

One invented faction, two ships at the start, a new ship from what is left over. Every number was worked out by hand. The same example stands in the standard and in every guide.

```mermaid
flowchart LR
  F["Fuel<br/>5.00 each"] --> M["Hauler mines<br/>20 ore a trip"] -- ore --> S["Smelter<br/>2 ore + 1.00<br/>make a plate"]
  K(["Kestrel"]) -- "ore at 2.00" --> S
  S -- plates --> C["Hauler carries<br/>10 plates a trip"] -- "12.00 each,<br/>200 a week" --> V(["Vega at Aurora"])
  F --> C
  V -- "what is left over" --> H["One more hauler<br/>700"]
```

A trip takes 4 hours and 4 fuel. A hauler makes 10 trips a week.

| cr | Week 1 | Week 2 | Week 3 | Week 4 |
|---|---:|---:|---:|---:|
| Haulers that mine, that carry | 1, 1 | 1, 2 | 2, 2 | 2, 2 |
| Received for plates | 1,200 | 2,400 | 2,400 | 2,400 |
| Fuel | −400 | −600 | −800 | −800 |
| Fees of the smelter | −100 | −200 | −200 | −200 |
| Ore bought | 0 | −400 | 0 | 0 |
| **Left over** | **700** | **1,200** | **1,400** | **1,400** |
| Put into a new hauler | −700 | −700 | 0 | 0 |
| Kept | 0 | 500 | 1,400 | 1,400 |

`make.py` writes `events.ndjson` and one policy for each week.

```sh
gaiap book examples/plates/events.ndjson examples/plates/week-2.policy.json > journal.ndjson
gaiap report journal.ndjson examples/plates/week-2.policy.json
```
