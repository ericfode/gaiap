# Small cases

One story of a few events for each rule of the [standard](../../STANDARD.md) that surprises. The [event guide](../../docs/events.md) explains the events.

```sh
gaiap book examples/book/cases/304-mining.ndjson examples/book/policy.json
```

| Rule | Story | The books then show | File |
|---|---|---|---|
| 101 | `pilot-3` leaves with a ship that cost 80 cr and with 12 cr | Shared out 80 + 12 = 92 cr. No cost, no loss | [101-leaver](cases/101-leaver.ndjson) |
| 102 | A mission lends 30 medicine and pays 80 cr. 10 are lost on the way and cost 25 cr | Never stock. 80 − 25 = 55 cr earned | [102-lent-cargo](cases/102-lent-cargo.ndjson) |
| 103 | 10.05 cr are shared over the weights 6, 1, 1 and 2 | 6.03 + 1.01 + 1.00 + 2.01 = 10.05 | [103-rounding](cases/103-rounding.ndjson) |
| 103 | Two units cost 0.05 cr and leave one after the other | 0.03 leave first, then 0.02 | [103-two-units](cases/103-two-units.ndjson) |
| 105 | 100 cr reach the treasury from five sources | Earned 52, support 5, borrowed 20, own 15, unexplained 100 − 52 − 5 − 20 − 15 = 8 | [105-hundred-credits](cases/105-hundred-credits.ndjson) |
| 108 | `pilot-1` flies `hauler-1` for 4 hours of work and 2 of travel, then waits 1 hour without a ship | 4 + 2 = 6 hours of the hauler | [108-hours](cases/108-hours.ndjson) |
| 201 | Three orders of 10 cr get no answer. A record shows that the first one bought 5 ore. A count then finds 80 cr | 10 for ore, 10 come back, 10 are missing: 100 − 10 − 10 = 80 | [201-no-answer](cases/201-no-answer.ndjson) |
| 203 | A count finds 90 cr where the books say 100. Later a receipt turns up for a fee of 10 cr before the count | The gap closes by itself: 100 − 10 = 90 | [203-late-receipt](cases/203-late-receipt.ndjson) |
| 203 | A count finds 100 cr too much, the next one 100 cr too little | Two open lines: 100 + 100 = 200 cr | [203-up-and-down](cases/203-up-and-down.ndjson) |
| 203 | The books hold 3 ore that cost 3 cr, and 5 are sold for 10 cr | 2 ore are found at the same cost. Profit 10 − 5 = 5 | [203-shortage](cases/203-shortage.ndjson) |
| 203 | The list of the game does not show `hauler-2`. Later a notice says that raiders took it before | First missing, then a loss of 70 cr on its own day. Nothing is open | [203-lost-ship](cases/203-lost-ship.ndjson) |
| 203 | 2 of 5 ore are missing. Lantern gives up the search, and then finds the receipt of the pilot who used one | Shrinkage 2 at first. In the end 1 used, 1 given up | [203-given-up](cases/203-given-up.ndjson) |
| 204 | A fee was booked with 3 cr and was 2. Another fee of 3 cr was never paid | The first keeps 3 − 1 = 2. The second comes back | [204-two-mistakes](cases/204-two-mistakes.ndjson) |
| 205 | The shelf holds 10 units for 100 cr. In one tick 10 more cost 140 cr, and 4 are sold for 80 | All of them cost 240 ÷ 20 = 12. Profit 80 − 48 = 32 | [205-one-tick](cases/205-one-tick.ndjson) |
| 301 | Vega pays 90 cr for 2 plates and a repair. Alone they would bring 80 and 20 cr | 90 × 80 ÷ 100 = 72 for the plates, 18 for the repair | [301-bundle](cases/301-bundle.ndjson) |
| 302 | An order for 5 ore sets 40 cr aside. 3 come for 24 cr, then it is cancelled | 100 − 24 = 76 cr are free again | [302-buy-order](cases/302-buy-order.ndjson) |
| 302 | A guest pays 60 cr for a berth of 3 days. One day is over | 60 ÷ 3 = 20 cr earned. The rest is a debt | [302-paid-ahead](cases/302-paid-ahead.ndjson) |
| 303 | 10 ore for 30 cr, a fee of 1 and a tax of 2 | 30 + 1 + 2 = 33 cr of stock. No cost yet | [303-landed-cost](cases/303-landed-cost.ndjson) |
| 303 | 2 plates that cost 6 cr and 4 cr on top go to Vega for 5 lamps | The lamps cost 6 + 4 = 10. A swap earns nothing | [303-swap](cases/303-swap.ndjson) |
| 303 | Nobody knows what 10 lamps and 10 relics cost. The lamps would bring 8 cr each. 5 of each are sold for 100 cr | Cost of the lamps 5 × 8 = 40. The relics are unpriced, so the profit is 200 − 40 = 160 at most | [303-old-stock](cases/303-old-stock.ndjson) |
| 304 | A trip burns 12 cr of fuel. 20 ore land first, 10 are still on board. They bring 20 gas with them | 12 × 20 ÷ 40 = 6 for the first 20. 10 + 10 of the rest get 3 each | [304-mining](cases/304-mining.ndjson) |
| 304 | A trip for 12 cr brings 20 gravel that bring 1 cr each and 2 pearls that bring 20 cr each | By worth and not by units: 12 × 20 ÷ 60 = 4 and 8 | [304-by-worth](cases/304-by-worth.ndjson) |
| 304 | 5 scrap from a wreck and a gift of 2 lamps are sold for 30 cr | They cost nothing. Profit 30 − 0 = 30, and no doubt about it | [304-loot](cases/304-loot.ndjson) |
| 305 | A smelter makes 8 plates from ore for 48 cr and spoils ore for 6 cr | Plates 48 − 6 = 42, waste 6 | [305-waste](cases/305-waste.ndjson) |
| 305 | 10 crystals, of which 3 have no cost, and 10 plates, of which 1 has none, become 20 lamps in two halves | The lamps cost 7 + 18 = 25. The worst part counts: 20 × 3 ÷ 10 = 6 of them are unpriced | [305-unpriced-input](cases/305-unpriced-input.ndjson) |
| 305 | A job took 10 ore for 10 cr and a fee of 2 cr. It has used 4 ore when it is cancelled | 6 ore for 6 cr come back. Waste 4 + 2 = 6 | [305-cancelled](cases/305-cancelled.ndjson) |
| 306 | 10 old plates cost 30 cr and will only bring 10. A relic cost 2 cr and will bring nothing. Then 5 plates are sold for 8 cr | Written down 30 − 10 = 20 and 2 − 0 = 2. Profit 8 − 5 = 3 | [306-write-down](cases/306-write-down.ndjson) |
| 307 | A yard builds a hauler from plates for 40 cr and takes 10 cr | 40 + 10 = 50 cr. No cost before it is sold, lost or written down | [307-built](cases/307-built.ndjson) |
| 307 | Two scanners of 5 cr are fitted to a hauler of 70 cr. One is taken out. The ship is sold for 80 cr | The ship cost 70 + 5 = 75. Gain 80 − 75 = 5. One scanner is back on the shelf | [307-modules](cases/307-modules.ndjson) |
| 307 | A smelter of 40 cr is taken apart. It gives 5 plates that will bring 25 cr | The plates cost 25, the rest is a loss: 40 − 25 = 15 | [307-scrapped](cases/307-scrapped.ndjson) |
| 308 | A hauler takes 10 plates for 30 cr to Aurora and burns 10 cr of fuel. 4 are sold for 40 cr | (30 + 10) ÷ 10 = 4 cr each. Profit 40 − 16 = 24 | [308-own-trip](cases/308-own-trip.ndjson) |
| 308 | Kestrel carries 10 plates for 30 cr and takes 8 cr of freight. 2 plates are lost, and Kestrel owes 12 cr for them | Lost 30 × 2 ÷ 10 = 6. The other 8 cost 24 + 8 = 32. Recovered 12 | [308-carrier](cases/308-carrier.ndjson) |
| 309 | Raiders take a hauler of 70 cr with 10 plates for 30 cr on board. The insurance cost 6 cr. Lantern asks it for 60 and gets 50 so far | Lost 70 + 30 = 100, insurance 6, recovered 50. A note says that 60 − 50 = 10 are still claimed | [309-raid](cases/309-raid.ndjson) |
| 310 | Lantern borrows 70 cr, pays 3 of interest and 20 back | Only the 3 cr are a cost. Still owed 70 − 20 = 50 | [310-loan](cases/310-loan.ndjson) |
| 313 | A permit costs 10 cr for 10 days. It becomes a cost evenly, on day 3 and at its end | 10 × 3 ÷ 10 = 3, then 7 | [313-permit](cases/313-permit.ndjson) |
| 314 | A rent of 7 cr for the week is owed on day 7 and paid on day 9 | A cost of day 7. Nothing is owed after day 9 | [314-rent](cases/314-rent.ndjson) |
| 316 | Lantern promises to buy water for 100 cr, and later for only 60. It carries a package, and losing that would cost 300 cr | No debt. Two notes: 60 promised, 300 at risk | [316-promise](cases/316-promise.ndjson) |
| 317 | `pilot-1` hands 5 plates for 15 cr to `pilot-2`, who gives 20 cr back | No sale and no profit. 20 cr and 5 plates change their place | [317-own-hands](cases/317-own-hands.ndjson) |
| 902 | Vega pays 50 cr for 100 shares of Lantern. Later 20 cr are declared for the holders | Paid in, never earned. A debt of 20 from the day it is declared | [902-shares](cases/902-shares.ndjson) |
| 1001 | `guest-water` wants guests. 4 come and drink water for 4 cr | 4 guests reached, at a cost of 4 cr. A goal earns nothing | [1001-goal](cases/1001-goal.ndjson) |

`expected.json` holds the balances at the end of each story, and `then` what the books said before a late receipt came. All of them were worked out by hand. Another program can test itself against them.

In a balance, what you own and what you spent stands above zero, what you earned, owe and paid in below it. After a change in `cases.py` run `python3 examples/book/make.py`.
