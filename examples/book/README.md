# Every event of the standard, ready to run

```sh
gaiap book examples/book/cases/304-mining.ndjson examples/book/policy.json
gaiap book examples/book/finder.ndjson examples/book/policy.json
```

```mermaid
flowchart LR
  M["make.py<br/>finder.py, cases.py"] --> E["events"] --> B{{"gaiap book"}} --> J["journal"]
  M --> X["expected.json<br/>worked out by hand"]
  J --> T{{"tests/book.py:<br/>the same?"}}
  X --> T
```

| File | Holds |
|---|---|
| `cases/*.ndjson` | One small story for each worked example of the standard |
| `expected.json` | The balances each story must end with, worked out by hand from the rule. Another program can test itself against them |
| `earlier.json` | What some stories say about an earlier time, once all is known |
| `finder.ndjson` | One event or a few for every row of the event finder, Annex A of the standard |
| `policy.json` | Places, parties, purposes and prices of all of them |

Run `python3 examples/book/make.py` after a change in `finder.py` or `cases.py`.

## Worked examples

| Rule | Story | The books then show | File |
|---|---|---|---|
| 101 | `pilot-3` leaves with a ship carried at 80 cr and 12 cr of cash | Distribution 80 + 12 = 92 cr, result 0 | [101-leaver](cases/101-leaver.ndjson) |
| 101 | Lantern ends with 90 cr and a workshop carried at 40 cr. The station takes the workshop, three members share the cash | Loss 40, distributed 3 × 30 = 90, left 130 − 40 − 90 = 0 | [101-the-end](cases/101-the-end.ndjson) |
| 102 | 20 plates that cost 30 cr lie in the locker of `pilot-5`, who is outside | Stock 30 cr: 0 free, 30 with others | [102-locker](cases/102-locker.ndjson) |
| 103.1 | Three ore at 30 cr and fuel for 6 cr become one plate | 3 ore made into something, 1 plate made, cost 30 + 6 = 36 cr | [103-recipe](cases/103-recipe.ndjson) |
| 103.2 | 10.05 cr are shared over the weights 6, 1, 1 and 2 | 6.03, 1.01, 1.00 and 2.01 cr. Together 10.05 | [103-rounding](cases/103-rounding.ndjson) |
| 103.2 | Two units cost 5 centi-cr and leave one after the other | 3 leave first, then 2 | [103-two-units](cases/103-two-units.ndjson) |
| 103.2 | A trip costs 3 centi-cr of fuel and 3 of fees. Half of the ore it brings has landed | It takes 6 ÷ 2 = 3 centi-cr: 2 of the fees, which come first by name, and 1 of the fuel | [103-kinds-of-cost](cases/103-kinds-of-cost.ndjson) |
| 105 | 100 cr reach the treasury from five sources | Revenue 52, support 5, debt 20, own transfer 15, unexplained 8 | [105-hundred-credits](cases/105-hundred-credits.ndjson) |
| 106 | Four units that cost 10 cr each are sold at 15 cr with a fee of 2 cr | Profit 60 − 40 − 2 = 18 cr, cash +58 | [106-sale](cases/106-sale.ndjson) |
| 201 | The server does not say whether Vega bought 4 water for 60 cr | Nothing booked, one open line until a record settles it | [201-uncertain](cases/201-uncertain.ndjson) |
| 201 | 10 water that cost 50 cr are sold. The wallet shows 90 cr for them, the public list of fills 100 cr | Sales 90, which both records support. The other 10 are one open line until somebody finds out | [201-two-records](cases/201-two-records.ndjson) |
| 201 | Within one cycle three guests buy one water each for 15 cr. Nothing else touches the tank or the wallet in between | One entry at the time of the last sale: 3 water, 45 cr, three receipts | [201-summed](cases/201-summed.ndjson) |
| 202 | A receipt says that Vega paid 60 cr for 4 water. It does not say when | An entry without a time, listed and in no total | [202-no-time](cases/202-no-time.ndjson) |
| 203 | On day 2 the treasury is 100 cr too high. On day 5 a sale of 62 cr from day 2 turns up | 62 cr of sales on day 2, 100 − 62 = 38 cr still open | [203-explained-in-part](cases/203-explained-in-part.ndjson) |
| 203 | The treasury rises 100 cr and later falls 100 cr, without explanation | Net 0, and two open lines: 100 + 100 = 200 cr | [203-up-and-down](cases/203-up-and-down.ndjson) |
| 203 | The books hold 3 ore and 5 are sold for 10 cr | 2 ore found, unpriced, at that moment. The sale goes on | [203-shortage](cases/203-shortage.ndjson) |
| 203 | On day 3 somebody reads a store at Borealis that was ours all along. It holds 40 water, and 10 of them were bought on day 2 | It opened with 40 − 10 = 30 water, unpriced. No income | [203-first-look](cases/203-first-look.ndjson) |
| 203 | On day 4 somebody counts 90 cr, and the books say 100. On day 5 a receipt turns up for a fee of 10 cr on day 2 | Booked on day 2, so the count agrees: 100 − 10 = 90. Nothing is open | [203-late-receipt](cases/203-late-receipt.ndjson) |
| 203 | An officer takes 40 of the 100 cr in the treasury and types a count of 100. No answer of the game stands behind it | The marks of the count are `asserted`, so the 100 cr were not checked. The game would have said 100 − 40 = 60 | [203-typed-count](cases/203-typed-count.ndjson) |
| 203 | The books hold three haulers of 80 cr. The game's list names two of them | 240 − 2 × 80 = 80 cr are missing, and stay open until the notice of the loss turns up | [203-lost-ship](cases/203-lost-ship.ndjson) |
| 203 | The notice of the loss turns up: raiders took the third hauler the day before the list was read | The loss of 80 cr stands on its own day. On the day of the list 240 − 80 = 160 cr are in the books, as on the list, and nothing is open | [203-ship-notice](cases/203-ship-notice.ndjson) |
| 203 | On day 3 an officer reads 500 cr in a wallet that the books never named, and says that they were there all along. The log of the game shows 40 cr for the first day | 40 cr complete the opening. 500 − 40 = 460 cr are an open line | [203-unknown-purse](cases/203-unknown-purse.ndjson) |
| 203 | Lantern sells a hauler for 100 cr. The receipt of its purchase for 80 cr has no time | The hauler was found at that moment, without a price: 100 − 0 = 100 cr of gain, "at most". The receipt is listed and in no total | [203-ship-nobody-saw](cases/203-ship-nobody-saw.ndjson) |
| 203 | On day 4 Lantern sells a hauler for 100 cr, and nobody knows how it came. On day 6 its receipt turns up: 80 cr on day 2 | It was bought and not found: 100 − 80 = 20 cr of gain on day 4 | [203-ship-receipt](cases/203-ship-receipt.ndjson) |
| 203 | A job is to make five plates. It has used four of the ten ore that cost 10 cr, and a fee of 3 cr. The list of the game no longer shows it | The six ore that waited cost 10 × 6 ÷ 10 = 6 cr, the job 4 + 3 = 7 cr. 6 + 7 = 13 cr are missing, and stay open until somebody finds out | [203-job-that-is-gone](cases/203-job-that-is-gone.ndjson) |
| 203 | The log of the game turns up: the job had given its five plates the day before | The plates cost 10 + 3 = 13 cr, on their own day. The count agrees, and nothing is open | [203-job-had-ended](cases/203-job-had-ended.ndjson) |
| 203 | A yard builds a hauler from plates for 40 cr and labor for 10 cr. The list of the game shows it, with one hauler still to come | It is there. 40 + 10 = 50 cr stay under construction | [203-ship-in-the-yard](cases/203-ship-in-the-yard.ndjson) |
| 204 | A week closed with a profit of 12 cr. A fuel receipt of 3 cr for that week arrives | 12 as known then, 12 − 3 = 9 as known now | [204-late-receipt](cases/204-late-receipt.ndjson) |
| 204 | A fee was booked with 3 cr and was in fact 2 cr. Another fee of 3 cr was for a different purpose | 3 − 2 = 1 cr comes back. The other 3 cr come back too, and 3 cr are booked where they belong | [204-two-mistakes](cases/204-two-mistakes.ndjson) |
| 204 | The shop earns 20 cr. Vega repairs it for 50 cr, payable later. Somebody takes the bill back and shows nothing for it | The books say +20 cr, and the correction names no receipt. If the bill stands after all, it is 20 − 50 = −30 | [204-typed-away](cases/204-typed-away.ndjson) |
| 205 | In one tick 10 units are bought for 140 cr and 4 are sold. The pool held 10 for 100 cr | Average 240 ÷ 20 = 12. Cost of sales 48, left 192 | [205-one-tick](cases/205-one-tick.ndjson) |
| 207 | A new version swaps an office carried at 900 cr for 600 cr and 40 plates | The plates cost 900 − 600 = 300 cr | [207-swap](cases/207-swap.ndjson) |
| 207 | The same swap of an office carried at 500 cr | The plates cost nothing. 600 − 500 = 100 cr are a one-time grant | [207-swap-with-a-gift](cases/207-swap-with-a-gift.ndjson) |
| 207 | Lantern has 100 cr and buys 10 ore for 40 cr. After a restart the 100 cr are back, and the ore is still there | The ore cost 40 cr. 100 − 60 = 40 cr are a one-time grant | [207-half-a-purchase](cases/207-half-a-purchase.ndjson) |
| 301 | A trip and a meal are sold together for 90 cr. Alone they cost 80 and 20. The meal is served | Revenue 18, unearned 72 | [301-bundle](cases/301-bundle.ndjson) |
| 302 | A buy order for 4 water at 10 cr with a fee of 1 % fills 2 at 9 cr | Paid 18.18, back 2.02, still set aside 20.20 | [302-buy-order](cases/302-buy-order.ndjson) |
| 302 | Vega pays Lantern 60 cr for a berth at Aurora for 30 days. 10 days pass | 60 × 10 ÷ 30 = 20 are earned, and 60 − 20 = 40 are still owed in time | [302-berth](cases/302-berth.ndjson) |
| 302 | An officer sets 900 of 1,000 cr aside for a purchase, shows the receipt, cancels the order and takes the credits. The purse agrees with the books. The game lists no open order | The purse was counted: 1,000 - 900 = 100 cr. The order was counted too: 0 of its 900 cr are there | [302-order-that-is-gone](cases/302-order-that-is-gone.ndjson) |
| 303 | 10 units for 100 cr, fee 1, tax 3, freight 6 | Cost 100 + 1 + 3 + 6 = 110 | [303-landed-cost](cases/303-landed-cost.ndjson) |
| 303 | Ore for 6 cr and gas for 3 cr come with one fee of 0.90 cr | Ore 0.90 × 6 ÷ 9 = 0.60, gas 0.30 | [303-one-fee](cases/303-one-fee.ndjson) |
| 303 | A pool of 10 cost 60 cr and 4 of its units have no price. 5 are sold for 50 cr | Known cost 30, 2 of the 5 sold are unpriced, 2 stay | [303-unpriced-pool](cases/303-unpriced-pool.ndjson) |
| 303 | Vega lets Lantern have 10 water for 0 cr, and 10 more cost 80 cr. 10 of the 20 are sold for 100 cr | Known cost 10 × 80 ÷ 20 = 40 cr. 10 × 10 ÷ 20 = 5 of those sold are unpriced, and 5 stay | [303-for-nothing](cases/303-for-nothing.ndjson) |
| 303 | 10 plates that cost 50 cr wait for a contract. 10 more are bought for 150 cr, and 10 are sold for 80 cr | One pool: 200 × 10 ÷ 20 = 100 cr leave. 80 − 100 = −20, and the 10 that wait cost 100 | [303-set-aside](cases/303-set-aside.ndjson) |
| 303 | 10 ore that cost 40 cr and 10 cr go for 8 plates | The plates cost 40 + 10 = 50 | [303-barter](cases/303-barter.ndjson) |
| 304 | A trip that cost 50 cr lands 24 ore and 16 gas, without prices | Ore 50 × 24 ÷ 40 = 30, gas 20 | [304-mining](cases/304-mining.ndjson) |
| 304 | A mission trip cost 46 cr, pays 200 cr and finds 5 silver ore with a bid of 6 cr | Worth 200 and 30. 46 × 200 ÷ 230 = 40 to the mission, 6 to the ore | [304-mission-and-ore](cases/304-mission-and-ore.ndjson) |
| 304 | A search burns 9 cr of fuel and 3 cr of supplies and finds nothing | 12 cr of cost: fuel 9, supplies 3 | [304-empty-trip](cases/304-empty-trip.ndjson) |
| 304 | Fuel for 10 cr brings 5 ore into the hold. The pilot sells 2 of them at Borealis. The way home burns fuel for 4 cr more | The two cost 10 × 2 ÷ 5 = 4. The other 3 come home for 6 + 4 = 10 | [304-sold-on-the-way](cases/304-sold-on-the-way.ndjson) |
| 305 | A job of 48 cr makes 8 plates and 2 scrap. The bids are 7.50 and 2 cr | Worth 60 and 4. Plates 48 × 60 ÷ 64 = 45, scrap 3 | [305-by-product](cases/305-by-product.ndjson) |
| 305 | A facility costs 60 cr a day for 12 normal runs and does 8 | 60 × 8 ÷ 12 = 40 into goods, 20 idle | [305-idle-capacity](cases/305-idle-capacity.ndjson) |
| 305 | The recipe takes 30 ore for 10 plates. 33 were used at 2 cr each | Plates 60, waste (33 − 30) × 2 = 6 | [305-waste](cases/305-waste.ndjson) |
| 305 | 10 of 30 ore have no price. They make 10 plates | 10 × 10 ÷ 30 = 3.33, so 4 plates are unpriced | [305-input-without-a-cost](cases/305-input-without-a-cost.ndjson) |
| 305 | A refinery on board leaves no record. Before there were 30 ore at 2 cr, afterwards 9 plates and no ore. The recipe makes 10 plates of 30 ore | By the recipe 10 plates cost 60 cr. One is missing: 60 ÷ 10 = 6 cr without an explanation | [305-no-record](cases/305-no-record.ndjson) |
| 306 | 10 plates for sale cost 80 cr. Bids cover 6 of them for 36 cr | Write off 48 − 36 = 12, carry 68 | [306-write-off](cases/306-write-off.ndjson) |
| 306 | A job for 10 plates has cost 70 cr and still needs 5 cr. The bids would bring 60 cr | Write off 70 − (60 − 5) = 15 now. The plates then cost 55 + 5 = 60 | [306-a-job](cases/306-a-job.ndjson) |
| 307 | A permit for 30 days costs 60 cr. 10 days pass | 60 × 10 ÷ 30 = 20 used, 40 left | [307-permit](cases/307-permit.ndjson) |
| 307 | A station of 160 cr is dismantled. Its core comes back at the 60 cr it cost | Core 60, loss 160 − 60 = 100 | [307-dismantled](cases/307-dismantled.ndjson) |
| 307 | A station carried at 700 cr is sold for 840 cr with 40 cr of fees | Gain 140 less fees 40 = 100 | [307-station-sold](cases/307-station-sold.ndjson) |
| 307 | One price of 840 cr buys a facility worth 500 cr, a ship worth 100 cr and 10 water with an ask of 10 cr | 840 × 5 ÷ 7 = 600, then 120 and 120 | [307-station-bought](cases/307-station-bought.ndjson) |
| 308 | A lot that cost 60 cr goes to Vega for 90 cr. Kestrel carries it for 8 cr | Profit 90 − 60 − 8 = 22, no second sale at payment | [308-freight-to-a-buyer](cases/308-freight-to-a-buyer.ndjson) |
| 308 | The same lot goes to an own station | The goods cost 60 + 8 = 68, no profit | [308-freight-inside](cases/308-freight-inside.ndjson) |
| 308 | 10 crates at 3 cr go to Borealis for 8 cr of fuel. 4 come back for 5 cr | They had left with 4 × 3 = 12, so they cost 12 again. Freight 15.20 + 5 − 12 = 8.20 | [308-coming-back](cases/308-coming-back.ndjson) |
| 308 | 10 crates that cost 30 cr come to Borealis for 10 cr. There lie 10 more, bought for 80 cr. 4 of the 20 go back for 2 cr | They arrive with 4 × 6 + 2 = 26 and had left with 4 × 3 = 12. Only 10 × 4 ÷ 20 + 2 = 4 came from trips. Freight 4, crates 26 − 4 = 22 | [308-dearer-shelf](cases/308-dearer-shelf.ndjson) |
| 308 | 10 water that cost 100 cr go to Borealis in the hold of `pilot-1`. 10 more that cost 100 cr come there on a trip for 8 cr. Then `pilot-1` loads 10 of the 20 | They cost 208 × 10 ÷ 20 = 104. The hold is no place to come back to, so none of it is freight | [308-same-ship-twice](cases/308-same-ship-twice.ndjson) |
| 308 | `pilot-1` buys 10 crates into the hold at Aurora for 100 cr. A trip to Borealis burns fuel for 8 cr. Then Vega buys them out of the hold at Aurora for 200 cr | They have come back to Aurora, so they cost 100 again, and the trip was freight, 8 | [308-sold-from-the-hold](cases/308-sold-from-the-hold.ndjson) |
| 308 | The same trip. Vega buys the crates out of the hold at Borealis for 200 cr and sells them back for 200 cr. Then `pilot-1` brings them home to Aurora | They were never sold. What the trip added came back with them: they cost 100 again, and the trip was freight, 8 | [308-sold-and-back](cases/308-sold-and-back.ndjson) |
| 308 | 10 crates that cost 30 cr are lost. The insurer pays 25 cr. Then the crates turn up at Borealis | Loss 30, recovered 30. The 25 are a debt until they are paid back | [308-back-after-insurance](cases/308-back-after-insurance.ndjson) |
| 309 | `pilot-2` loses a ship of 80 cr with 10 crates of 30 cr. Insurance pays 60 cr. `pilot-1` picks up 4 crates | Loss 110. Recoveries 60 + 30 × 4 ÷ 10 = 72 | [309-wreck](cases/309-wreck.ndjson) |
| 309 | `pilot-2` says that raiders took 4 of 10 crates that cost 30 cr. Nobody can show it until the private log turns up two days later | First 30 × 4 ÷ 10 = 12 cr are missing. The log makes them a loss, on the day on which they went missing | [309-robbed](cases/309-robbed.ndjson) |
| 309 | 14 cr of a premium are left when a policy for 21 cr takes the place of the old one, and the insurer gives 13 cr back | 21 − 13 = 8 are paid. The new advance is 21, and 14 − 13 = 1 is used up | [309-a-new-policy](cases/309-a-new-policy.ndjson) |
| 310 | Lantern lends Vega 100 cr for 10 days at 10 cr of interest. 4 days pass | Claim 100, interest 10 × 4 ÷ 10 = 4 | [310-loan](cases/310-loan.ndjson) |
| 310 | `pilot-5` buys 10 plates that cost 80 cr for 200 cr and never pays. Lantern gives the claim up | 200 − 80 − 200 = −80 cr. As a gift to the friend it would read +120 | [310-nobody-pays](cases/310-nobody-pays.ndjson) |
| 310 | A ship carried at 80 cr secures a loan of 60 cr and another one of 50 cr | It stands beside both. 60 + 50 − 80 = 30 cr are not covered | [310-pledged-twice](cases/310-pledged-twice.ndjson) |
| 310 | Vega posts a package at Aurora, covered for 200 cr. Kestrel loses it, and later pays its debt | 25 + 6 − 200 = −169, then 200 + 100 = 300 come back | [310-freight-insured](cases/310-freight-insured.ndjson) |
| 311 | Property tax of 14 cr for a week, 3 of its 7 days in the period | 14 × 3 ÷ 7 = 6 owed | [311-property-tax](cases/311-property-tax.ndjson) |
| 312 | A delivery pays 8.40 cr. The receipt shows a bonus of 0.40 cr from the Reserve | Services 8.00, support 0.40 | [312-reserve-bonus](cases/312-reserve-bonus.ndjson) |
| 312 | Lantern loses 40 cr in a week. `pilot-5` forgives a loan of 500 cr | The result stays −40. The 500 are a contribution | [312-forgiven](cases/312-forgiven.ndjson) |
| 312 | Lantern has 100 cr and owes 300 cr. `pilot-5` pays in 500 cr on day 7 and gets them back on day 9 | It was a loan, so nothing was paid in or out. At the close of day 7: 100 + 500 − 300 − 500 = −200 | [312-one-night](cases/312-one-night.ndjson) |
| 312 | 10 plates cost 120 cr. `pilot-5` brings 10 more that cost 80 cr, and gets 10 back two days later | It was a loan. The plates go back at the 80 cr they came for, and those that stay cost 120 cr as before | [312-borrowed-plates](cases/312-borrowed-plates.ndjson) |
| 312 | 10 old plates cost 80 cr and would bring 10 cr. `pilot-5` gets them for nothing | The distribution is 10, and 80 − 10 = 70 are a loss | [312-old-plates](cases/312-old-plates.ndjson) |
| 312 | 20 old plates cost 160 cr. `pilot-5` gets 10 of them, and later the other 10. Others bid 1 cr each for 10 | The bid tests the first 10: 10 are a distribution, 80 − 10 = 70 a loss. Nobody bids for the rest, so all 80 are a distribution. One gift of 20 gives the same | [312-two-gifts](cases/312-two-gifts.ndjson) |
| 313 | A treaty costs 50 cr, a berth fixed for 30 days 60 cr. 10 days pass | Treaty 50 at once. Berth 20 used, 40 left | [313-treaty-and-berth](cases/313-treaty-and-berth.ndjson) |
| 313 | The right to build one kind of hull costs 500 cr and has no end date. The first ship takes materials of 300 cr, work of 40 cr and the empire's share of 30 cr | The right stays 500. The ship costs 300 + 40 + 30 = 370 | [313-licence](cases/313-licence.ndjson) |
| 314 | 86 cycles of rent at 3 cr end in the period. 200 cr are paid | Cost 258, still owed 58 | [314-rent](cases/314-rent.ndjson) |
| 314 | Whoever stays 28 days gets a hauler of 84 cr. `pilot-2` has stayed for 7 | 84 × 7 ÷ 28 = 21 cr are earned and owed. 84 − 21 = 63 are still a promise | [314-stay](cases/314-stay.ndjson) |
| 314 | `pilot-2` sells goods of the group for 60 cr and may keep one tenth | Sales 60, pay 6, of the wallet 54 belong to the group | [314-pay](cases/314-pay.ndjson) |
| 315 | Customs assess 50 cr, collect 30 cr and seize goods that cost 12 cr | Cost 30 + 12 = 42. The other 20 are only a note | [315-customs](cases/315-customs.ndjson) |
| 316 | Kestrel's side: a package covered for 3,000 cr, one covered for 200 cr and one without cover | At the worst 3,300 + 300 + 500 = 4,100 | [316-packages-in-custody](cases/316-packages-in-custody.ndjson) |
| 317 | 10 units that cost 100 cr are sold to Vega for 200 cr and bought back for 210 cr | Sales 0, other cost 210 − 200 = 10, stock 100 | [317-round-trip](cases/317-round-trip.ndjson) |
| 317 | 10 units that cost 100 cr are on the shelf. Vega sells Lantern ten more for 210 cr and buys ten for 200 cr two days later | Not bought. Sales 0, other cost 210 − 200 = 10, stock 100 + 210 − 210 = 100 | [317-bought-first](cases/317-bought-first.ndjson) |
| 317 | The store at Aurora sells Vega 10 plates that cost 100 cr for 200 cr. Two days later a ship that is docked there buys them back for 210 cr | Store and ship are at one station, so the plates came back: other cost 210 − 200 = 10, and they cost 100 as before | [317-through-a-hold](cases/317-through-a-hold.ndjson) |
| 317 | A hauler cost 500 cr. `pilot-5` sells Lantern a second one for 80 cr, and two days later buys the first one for 80 cr | One hauler came and one went back, so nothing was bought. The one that stays has the old cost, 500 cr | [317-another-ship](cases/317-another-ship.ndjson) |
| 317 | 10 crates cost 90 cr. Vega sells Lantern 10 more for 30 cr, and gets 10 back for nothing | Not bought, but paid for: 30 cr of aid. The crates that stay cost 90 cr as before | [317-returned-for-nothing](cases/317-returned-for-nothing.ndjson) |
| 317 | 10 plates that cost 80 cr go to `pilot-5` for 100 cr. `pilot-6`, who only passes them on, sells them back for 101 cr | Not sold. Stock stays 80, other cost 101 − 100 = 1 | [317-go-between](cases/317-go-between.ndjson) |
| 317 | A hauler that cost 80 cr goes to `pilot-5` for 500 cr and comes back two days later for 500 cr | Not sold. The ship stands at 80 cr as before, and nothing is earned | [317-ship](cases/317-ship.ndjson) |
| 317 | `pilot-5` pays 80 cr for 10 crates that cost 80 cr. Two days later 5 crates come back for 40 cr | The other 5 stay sold: 40 − 40 = 0. From the first day on 5 crates of 40 cr were only with the friend, and 40 cr were owed | [317-half](cases/317-half.ndjson) |
| 317 | 10 plates that cost 80 cr go to `pilot-7` for 100 cr. Two days later the pilot joins and brings them along | Not sold. The plates cost 80 cr as before, and the 100 cr are what the pilot paid in | [317-joins](cases/317-joins.ndjson) |
| 317 | 10 crates that cost 30 cr are given to Kestrel, which brings them back a day later | Not given. The crates cost 30 cr as before, and there is no aid | [317-gift-returned](cases/317-gift-returned.ndjson) |
| 317 | 10 plates that cost 80 cr go to `pilot-5` for 1 ore and 499 cr, and come back for 500 cr | The 499 cr were the price. Not sold: stock 80, other cost 500 − 499 = 1 | [317-after-a-swap](cases/317-after-a-swap.ndjson) |
| 317 | `pilot-1` fills an own sell order: 2 water that cost 20 cr for 30 cr, with a fee of 0.30 cr | Nothing is earned and the water still costs 20 cr. The price stays with the transfer, and only the fee is a cost | [317-own-order](cases/317-own-order.ndjson) |
| 317 | Lantern sells Vega plates that cost 100 cr for 200 cr, and buys crates from Vega for 200 cr | Cash as before, profit 200 − 100 = 100. Two deals, because other goods came than went | [317-two-good-deals](cases/317-two-good-deals.ndjson) |
| 317 | `pilot-5`, a friend, buys a hauler that cost 80 cr. The price is 1 cr | What was paid: 1 − 80 = −79 | [317-one-credit](cases/317-one-credit.ndjson) |
| 317 | 10 plates that cost 80 cr go to a friend for 100 cr. Ten days later they come back for 101 cr, as agreed | Not sold. Stock stays 80, the 100 are a loan, 101 − 100 = 1 is interest | [317-sold-for-ten-days](cases/317-sold-for-ten-days.ndjson) |
| 318 | A job took in 70 cr nine days ago. Cancelling would return goods of 25 cr | Carry 25, which is 10 of the 28 ore in the pool. Waste 70 − 25 = 45 | [318-stuck-job](cases/318-stuck-job.ndjson) |
| 403 | A trip of 48 cr brings 8 amber and 4 gravel. Somebody bids 0.10 cr for amber, and others sell it for 9 cr | 0.10 is below 9 ÷ 2 = 4.50, so it is no price, and the units count: 48 × 8 ÷ 12 = 32 and 16 | [403-bargain](cases/403-bargain.ndjson) |
| 403.1 | A trip of 50 cr brings 10 crystals and 40 gravel. The bid for a crystal is 10 cr, nobody bids for gravel | The crystals are worth 100, so they take all 50. The gravel is unpriced | [403-gravel](cases/403-gravel.ndjson) |
| 403.1 | A trip of 50 cr brings 10 pearls and 44 gravel. The only bid, 10 cr, is for 4 pearls | 4 pearls take 40. The other 10 go to 6 pearls and 44 gravel: 10 × 6 ÷ 50 = 1.20 and 8.80 | [403-depth](cases/403-depth.ndjson) |
| 403.1 | A job of 48 cr makes 2 scrap with a bid of 2 cr and 10 beams that nobody bids for | Scrap 2 × 2 = 4, beams 48 − 4 = 44 | [403-no-bid](cases/403-no-bid.ndjson) |
| 403.1 | A meal of 20 cr, a trip of 80 cr and advice without a price are sold together for 150 cr | 20, 80 and 150 − 20 − 80 = 50 | [403-advice](cases/403-advice.ndjson) |
| 403.1 | 4 water and 2 tea cost 96 cr together. The asks are 10 and 20 cr | Worth 40 and 40, so 96 × 40 ÷ 80 = 48 each | [403-one-price](cases/403-one-price.ndjson) |
| 403.1 | A trip of 12 cr moves 10 lamps with a bid of 8 cr, and 20 crates that cost 40 cr and have no bid | The lamps take part with 80, the crates with 40: 12 × 80 ÷ 120 = 8 and 4 | [403-own-goods](cases/403-own-goods.ndjson) |
| 804 | Somebody nobody classified buys 9 water for 90 cr | Sales 90, the buyer named as `stranger`, which the policy does not know | [804-unknown-party](cases/804-unknown-party.ndjson) |
| 804 | Upkeep of 108 cr, and nobody knows what 11 cr of it were for | 42 + 35 + 20 = 97 by purpose, 11 without one | [804-no-purpose](cases/804-no-purpose.ndjson) |
| 804 | Of 52 cr that came in, 5 cr have no explanation | Services 47, unexplained 5, never revenue 52 | [804-open-receipt](cases/804-open-receipt.ndjson) |
| 806 | On day 7 10 plates that cost 80 cr go to Vega for 100 cr. On day 8 they come back for 101 cr | On day 7 there was no sale: the plates stand at 80, and 100 are owed. 101 − 100 = 1 is a cost of day 8 | [806-next-day](cases/806-next-day.ndjson) |
| 1001 | A haul burned fuel for 9 cr. Afterwards the leader gives 3 cr of it to the guests | Haul 9 − 3 = 6, guests 3. The entry names the decision, and the first one stays as it was | [1001-another-purpose](cases/1001-another-purpose.ndjson) |

## Minimum cases of section 804

The first ten are the tests `MinimumCases` in [`tests/book.py`](../../tests/book.py). The others are files:

| Case | File |
|---:|---|
| 11 | [303-unpriced-pool](cases/303-unpriced-pool.ndjson) |
| 12 | [203-explained-in-part](cases/203-explained-in-part.ndjson) |
| 13 | [205-one-tick](cases/205-one-tick.ndjson) |
| 14 | [304-mining](cases/304-mining.ndjson) |
| 15 | [305-idle-capacity](cases/305-idle-capacity.ndjson) |
| 16 | [302-buy-order](cases/302-buy-order.ndjson) |
| 17 | [309-wreck](cases/309-wreck.ndjson) |
| 18 | [317-round-trip](cases/317-round-trip.ndjson), [317-bought-first](cases/317-bought-first.ndjson) |
| 19 | [318-stuck-job](cases/318-stuck-job.ndjson) |
| 20 | [804-unknown-party](cases/804-unknown-party.ndjson) |
| 21 | [804-no-purpose](cases/804-no-purpose.ndjson) |
| 22 | [804-open-receipt](cases/804-open-receipt.ndjson) |

## Event finder

Every row of Annex A, the events that say it, and the moves they give. Moves inside one account, registers and unpriced units are left out unless the row is about them.

### Gaps and changes of the game

| What happened | Say | Moves | Ids |
|---|---|---|---|
| The books begin with a count | `open` | `equity:opening → asset:cash`<br/>`equity:opening → asset:stock`<br/>`equity:opening → asset:plant`<br/>`in:opening → held:free`<br/>`in:opening → held:service` | f1 |

### Buying and selling

| What happened | Say | Moves | Ids |
|---|---|---|---|
| Buy from the market | `buy` | `asset:cash → asset:stock`<br/>`in:bought → held:free` | f2 |
| Sell on the market | `sell` | `revenue:goods → asset:cash`<br/>`asset:cash → expense:fee`<br/>`asset:stock → expense:goods`<br/>`held:free → out:sold` | f3 |
| The Galactic Reserve adds to the price | `collect` | `revenue:support → asset:cash` | f4 |
| Post a buy order | `begin` | `asset:cash → asset:restricted` | f5 |
| Buy order fills | `buy` | `asset:restricted → asset:stock`<br/>`in:bought → held:free` | f6 |
| Better price, or order cancelled | `move` + `close` | `asset:restricted → asset:cash` | f7 to f8 |
| Post a sell order | `begin` | `held:free → held:reserved` | f9 |
| Sell order fills | `sell` | `revenue:goods → asset:cash`<br/>`asset:cash → expense:fee`<br/>`asset:stock → expense:goods`<br/>`held:reserved → out:sold` | f10 |
| One call sells some and lists the rest | `sell` + `begin` | `revenue:goods → asset:cash`<br/>`asset:stock → expense:goods`<br/>`held:free → out:sold`<br/>`held:free → held:reserved` | f11 to f12 |
| Own order filled by an own pilot. The money in the same event keeps the price | `move` + `spend` | `asset:cash → expense:fee`<br/>`held:reserved → held:free` | f13 to f14 |
| Sell now, be paid later | `sell` + `collect` | `revenue:goods → asset:receivable`<br/>`asset:stock → expense:goods`<br/>`held:free → out:sold`<br/>`asset:receivable → asset:cash` | f15 to f16 |
| Receive an advance, then finish the work | `collect` + `earn` | `liability:unearned → asset:cash`<br/>`revenue:service → liability:unearned` | f17 to f18 |
| Barter | `buy` | `asset:stock → asset:stock`<br/>`held:free → out:sold`<br/>`in:bought → held:free` | f19 |
| Sell intel, maps, advice or safe passage | `earn` | `revenue:service → asset:cash` | f20 |
| Sell to a member at cost in the company store. Outside the group it is a sale to a related party | `move` | `asset:stock → asset:stock`<br/>`held:free → held:free`<br/>`asset:cash → asset:cash` | f21 |
| Sell and buy back from the same party. Within the idle limit nobody has to say so. The first entry is corrected: the buyer only had the goods, and the money was owed. Only the difference stays. `of` names a sale that is older. What you bought first and hand back was never bought | `sell` + `buy` | `revenue:goods → asset:cash`<br/>`asset:stock → expense:goods`<br/>`held:free → out:sold`<br/>`asset:cash → revenue:goods`<br/>`expense:goods → asset:stock`<br/>`out:sold → held:free`<br/>`liability:borrowed → asset:cash`<br/>`held:free → held:away`<br/>`held:away → held:free`<br/>`asset:cash → liability:borrowed`<br/>`asset:cash → expense:other` | f22 to f23 |
| Sale stock would bring less than it cost | `impair` | `asset:writedown → expense:impairment` | f24 |

### Getting goods

| What happened | Say | Moves | Ids |
|---|---|---|---|
| A trip starts and burns fuel | `begin` + `use` | `asset:stock → asset:wip`<br/>`held:free → out:used` | f25 to f26 |
| Pay a toll, a tow or safe passage on the way. Without a trip it is a cost at once | `spend` | `asset:cash → asset:wip`<br/>`asset:cash → expense:fee` | f27 to f28 |
| Mined or hunted goods land | `yield` | `asset:wip → asset:stock`<br/>`in:mined → held:free` | f29 |
| Loot or salvage lands | `yield` | `asset:wip → asset:stock`<br/>`in:looted → held:free`<br/>`in:salvaged → held:free` | f30 |
| Sell a wreck to a yard, keep its modules. The wreck is stock for a moment, so its cost passes through the shelf | `begin` + `use` + `yield` + `sell` | `asset:stock → asset:wip`<br/>`held:free → out:used`<br/>`asset:wip → asset:stock`<br/>`in:salvaged → held:free`<br/>`revenue:goods → asset:cash`<br/>`asset:stock → expense:goods`<br/>`held:free → out:sold` | f31 to f34 |
| A trip brings nothing | `begin` + `use` + `spend` + `close` | `asset:stock → asset:wip`<br/>`held:free → out:used`<br/>`asset:cash → asset:wip`<br/>`asset:wip → expense:fuel`<br/>`asset:wip → expense:supplies` | f35 to f38 |
| Receive goods as a gift | `gain` | `in:given → held:free` | f39 |

### Making

| What happened | Say | Moves | Ids |
|---|---|---|---|
| Queue a job. `makes` says what it will give, `recipe` how, `with` which machine does it | `begin` | `asset:cash → asset:restricted`<br/>`held:free → held:reserved` | f40 |
| A run starts | `use` + `spend` | `asset:stock → asset:wip`<br/>`asset:restricted → asset:wip`<br/>`liability:payable → asset:wip`<br/>`held:reserved → held:job` | f41 to f43 |
| A run ends | `yield` | `asset:wip → asset:stock`<br/>`held:job → out:spent`<br/>`in:made → held:free` | f44 |
| Cancel a job | `begin` + `spend` + `close` | `asset:cash → asset:restricted`<br/>`held:free → held:reserved`<br/>`asset:restricted → asset:wip`<br/>`asset:restricted → asset:cash`<br/>`asset:wip → expense:waste`<br/>`held:reserved → held:free` | f45 to f47 |
| Facility stands idle | `spend` | `liability:payable → expense:idle` | f48 |
| Recycle goods | `begin` + `yield` | `held:free → held:reserved`<br/>`asset:stock → asset:wip`<br/>`held:reserved → held:job`<br/>`asset:wip → asset:stock`<br/>`held:job → out:spent`<br/>`in:made → held:free` | f49 to f50 |
| A machine converts goods without a record. From two counts and the recipe, so its basis is `estimated` | `begin` + `yield` | `held:free → held:reserved`<br/>`asset:stock → asset:wip`<br/>`held:reserved → held:job`<br/>`asset:wip → asset:stock`<br/>`held:job → out:spent`<br/>`in:made → held:free` | f51 to f52 |
| A farm or herd cycle | `begin` + `yield` | `held:free → held:reserved`<br/>`asset:stock → asset:wip`<br/>`held:reserved → held:job`<br/>`asset:wip → asset:stock`<br/>`held:job → out:spent`<br/>`in:made → held:free` | f53 to f54 |
| Unpack a fuel cell | `buy` + `begin` + `yield` | `held:free → held:reserved`<br/>`asset:stock → asset:wip`<br/>`held:reserved → held:job`<br/>`asset:wip → asset:stock`<br/>`held:job → out:spent`<br/>`in:made → held:free`<br/>`asset:cash → asset:stock`<br/>`in:bought → held:free` | f55 to f57 |

### Moving and carrying

| What happened | Say | Moves | Ids |
|---|---|---|---|
| Move goods between own places | `begin` + `use` + `yield` | `asset:stock → asset:stock`<br/>`asset:stock → asset:wip`<br/>`asset:wip → asset:stock`<br/>`held:free → held:transit`<br/>`held:transit → held:free`<br/>`held:free → out:used` | f58 to f60 |
| Hand a package to an outside carrier | `begin` + `spend` | `asset:cash → asset:restricted`<br/>`asset:cash → asset:wip`<br/>`held:free → held:away` | f61 to f62 |
| It arrives at an own place. The reward joins the fee in the lot first, then both go to the goods | `spend` + `yield` | `asset:restricted → asset:wip`<br/>`asset:wip → asset:stock`<br/>`held:away → held:free` | f63 to f64 |
| It arrives at the buyer | `begin` + `spend` + `sell` + `close` | `asset:cash → asset:restricted`<br/>`asset:cash → asset:wip`<br/>`held:free → held:away`<br/>`revenue:goods → asset:receivable`<br/>`asset:stock → expense:goods`<br/>`asset:restricted → expense:freight`<br/>`asset:wip → expense:freight`<br/>`held:away → out:sold` | f65 to f69 |
| It fails or comes back | `begin` + `spend` + `close` | `asset:cash → asset:restricted`<br/>`asset:cash → asset:wip`<br/>`held:free → held:away`<br/>`asset:restricted → asset:cash`<br/>`asset:wip → expense:freight`<br/>`held:away → held:free` | f70 to f72 |
| Prepare to move a mobile base or a station, then move it. The fuel waits until it moves | `begin` + `use` + `close` | `held:free → held:reserved`<br/>`asset:stock → expense:fuel`<br/>`held:reserved → out:used` | f73 to f75 |
| Carry a package for others and deliver it | `begin` + `close` + `earn` | `custody:owner → held:custody`<br/>`held:custody → custody:owner`<br/>`revenue:service → asset:cash` | f76 to f78 |
| Lose a package of others | `begin` + `lose` + `spend` + `close` | `custody:owner → held:custody`<br/>`held:custody → custody:owner`<br/>`liability:payable → expense:penalty` | f79 to f82 |
| Deliver late | `spend` | `asset:cash → expense:penalty` | f83 |
| A hired carrier loses your goods | `begin` + `lose` + `apply` + `close` | `held:free → held:away`<br/>`asset:stock → expense:loss`<br/>`held:away → out:lost`<br/>`revenue:recovery → asset:receivable` | f84 to f87 |
| Others post freight at an own station. The fee when it is posted, the premium when the contract ends | `earn` + `begin` + `close` | `revenue:service → asset:cash` | f88 to f91 |
| A package insured at an own station is lost. What the carrier pays back is a recovery | `spend` + `collect` | `asset:cash → expense:credit`<br/>`revenue:recovery → asset:cash` | f92 to f93 |
| Passengers arrive | `earn` + `use` | `revenue:service → asset:cash`<br/>`asset:stock → expense:supplies`<br/>`held:free → out:used` | f94 to f95 |
| A guest pays the station | `earn` + `use` | `revenue:service → asset:cash`<br/>`asset:stock → expense:supplies`<br/>`held:free → out:used` | f96 to f97 |
| Outsiders pay market fees, tolls, repairs or rent at an own station | `earn` | `revenue:service → asset:cash` | f98 |
| Outsiders buy fuel from the own tank | `sell` | `revenue:goods → asset:cash`<br/>`asset:stock → expense:goods`<br/>`held:free → out:sold` | f99 |

### Ships, stations and facilities

| What happened | Say | Moves | Ids |
|---|---|---|---|
| Buy a ship or facility | `buy` | `asset:cash → asset:plant`<br/>`in:bought → held:service` | f100 |
| Commission a ship | `begin` + `spend` + `yield` | `asset:cash → asset:restricted`<br/>`asset:restricted → asset:plant`<br/>`in:made → held:service` | f101 to f103 |
| Cancel a commission. Parts that the yard had bought for you come to you | `begin` + `spend` + `buy` + `close` | `asset:cash → asset:restricted`<br/>`asset:restricted → asset:plant`<br/>`asset:restricted → asset:cash`<br/>`asset:restricted → asset:stock`<br/>`asset:plant → expense:waste`<br/>`in:bought → held:free` | f104 to f107 |
| Found a station, outpost or gate | `buy` + `begin` + `use` + `spend` + `yield` | `asset:cash → asset:plant`<br/>`asset:stock → asset:plant`<br/>`held:free → out:spent`<br/>`in:made → held:service`<br/>`asset:cash → asset:stock`<br/>`in:bought → held:free` | f108 to f112 |
| Build or improve | `use` + `spend` | `asset:stock → asset:plant`<br/>`asset:cash → asset:plant`<br/>`held:free → out:spent` | f113 to f114 |
| Fit a module. Taken off, it goes back | `move` | `asset:stock → asset:plant`<br/>`held:free → held:service`<br/>`asset:plant → asset:stock`<br/>`held:service → held:free` | f115 to f116 |
| Repair, hire replacement crew, treat the injured | `spend` + `use` | `asset:cash → expense:upkeep`<br/>`asset:stock → expense:upkeep`<br/>`held:free → out:used` | f117 to f118 |
| Station upkeep of a cycle | `use` | `asset:stock → expense:upkeep`<br/>`held:free → out:used` | f119 |
| Rent of a finished cycle | `spend` + `pay` | `liability:payable → expense:upkeep`<br/>`asset:cash → liability:payable` | f120 to f121 |
| Rent a facility out | `collect` + `earn` | `liability:unearned → asset:cash`<br/>`revenue:service → liability:unearned` | f122 to f123 |
| Buy a berth or a permit with an end date | `begin` | `asset:cash → asset:right`<br/>`memo:contra → memo:life` | f124 |
| Buy a licence for a ship design. No end date, so nothing wears | `begin` | `asset:cash → asset:right` | f125 |
| Wear, by a rule others can check | `wear` | `asset:wear → expense:wear`<br/>`memo:life → memo:contra` | f126 |
| Dismantle, or scrap a ship | `buy` + `yield` | `asset:cash → asset:plant`<br/>`in:bought → held:service`<br/>`asset:plant → asset:stock`<br/>`asset:plant → expense:impairment`<br/>`held:service → out:spent`<br/>`in:salvaged → held:free` | f127 to f128 |
| Sell a ship, facility or station. A ship above its carrying amount, then a station below it | `sell` | `asset:plant → asset:cash`<br/>`revenue:gain → asset:cash`<br/>`asset:cash → expense:fee`<br/>`asset:plant → expense:impairment`<br/>`held:service → out:sold` | f129 to f130 |
| Buy a station with everything in it. One price for all of it. The water takes part with its ask, the others with the cost of their materials in `weight` | `buy` | `asset:cash → asset:plant`<br/>`asset:cash → asset:stock`<br/>`in:bought → held:service`<br/>`in:bought → held:free` | f131 |
| Deliver a captured ship | `begin` + `use` + `yield` | `asset:stock → asset:wip`<br/>`held:free → out:used`<br/>`asset:wip → asset:plant`<br/>`in:looted → held:service` | f132 to f134 |
| Launch a drone or set a beacon. Recalled, it goes back | `begin` + `close` | `asset:stock → asset:plant`<br/>`held:free → held:service`<br/>`asset:plant → asset:stock`<br/>`held:service → held:free` | f135 to f136 |
| Lay a mine, fire ammunition | `use` | `asset:stock → expense:supplies`<br/>`held:free → out:used` | f137 |
| Fight in the arena. The ship comes back whole | `use` | `asset:stock → expense:supplies`<br/>`held:free → out:used` | f138 |
| A ship's generator feeds a station. An own station, then the station of somebody else | `use` | `asset:stock → expense:upkeep`<br/>`asset:stock → expense:aid`<br/>`held:free → out:used`<br/>`held:free → out:given` | f139 to f140 |
| A store is confiscated or cannot be reached. Same cost, with someone else | `begin` | `held:free → held:away` | f141 |

### Loss and rescue

| What happened | Say | Moves | Ids |
|---|---|---|---|
| Lose a ship with its cargo and the jobs on board | `move` + `begin` + `use` + `lose` + `close` | `held:free → held:reserved`<br/>`asset:stock → asset:wip`<br/>`held:reserved → held:job`<br/>`asset:plant → expense:loss`<br/>`asset:stock → expense:loss`<br/>`asset:wip → expense:loss`<br/>`held:service → out:lost`<br/>`held:free → out:lost`<br/>`held:job → out:lost` | f142 to f146 |
| Robbed, boarded, jettisoned, decayed, starved | `lose` | `asset:stock → expense:loss`<br/>`held:free → out:lost` | f147 |
| An empire or a station takes a facility | `lose` | `asset:plant → expense:loss`<br/>`held:service → out:lost` | f148 |
| Buy insurance | `begin` + `wear` | `asset:cash → asset:advance`<br/>`asset:advance → expense:premium`<br/>`memo:contra → memo:life`<br/>`memo:life → memo:contra` | f149 to f150 |
| Insurance pays | `begin` + `collect` + `close` | `memo:contra → memo:claimed`<br/>`revenue:recovery → asset:cash` | f151 to f153 |
| Get cargo back from an own wreck | `begin` + `use` + `gain` + `close` | `asset:stock → asset:wip`<br/>`held:free → out:used`<br/>`revenue:recovery → asset:stock`<br/>`in:salvaged → held:free`<br/>`asset:wip → expense:fuel` | f154 to f157 |
| Wallet topped up after a loss, starter ship | `collect` + `gain` | `revenue:grant → asset:cash`<br/>`in:given → held:service` | f158 to f159 |

### Missions

| What happened | Say | Moves | Ids |
|---|---|---|---|
| Receive goods to carry or use | `begin` | `custody:owner → held:custody` | f160 |
| Complete a mission | `begin` + `use` + `close` + `earn` + `yield` | `asset:stock → asset:wip`<br/>`held:free → out:used`<br/>`held:custody → custody:owner`<br/>`revenue:service → asset:cash`<br/>`in:given → held:free`<br/>`asset:wip → asset:stock`<br/>`asset:wip → expense:fuel` | f161 to f165 |
| Lose what was handed out. Owed, or taken from the wallet at once | `begin` + `lose` + `spend` | `custody:owner → held:custody`<br/>`held:custody → custody:owner`<br/>`liability:payable → expense:penalty`<br/>`asset:cash → expense:penalty` | f166 to f168 |
| Work off a debt | `earn` | `revenue:service → liability:payable` | f169 |
| Post a mission of the faction | `begin` | `asset:cash → asset:restricted`<br/>`held:free → held:reserved` | f170 |
| Someone completes it. Inside the group it is an own transfer | `spend` + `use` + `close` | `asset:restricted → expense:labor`<br/>`asset:stock → expense:labor`<br/>`held:reserved → out:given` | f171 to f173 |
| Rescue or be rescued by private agreement. Here as an agreed service | `earn` | `revenue:service → asset:cash` | f174 |

### Authorities, treaties and war

| What happened | Say | Moves | Ids |
|---|---|---|---|
| Tax builds up, is paid | `spend` + `pay` | `liability:tax → expense:tax`<br/>`asset:cash → liability:tax` | f175 to f176 |
| Pay tax ahead, use it, get it back | `pay` + `spend` + `apply` + `collect` | `asset:cash → asset:advance`<br/>`asset:advance → liability:tax`<br/>`asset:advance → asset:cash`<br/>`liability:tax → expense:tax` | f177 to f180 |
| Customs fine and seizure | `spend` + `lose` | `asset:cash → expense:penalty`<br/>`asset:stock → expense:loss`<br/>`held:free → out:lost` | f181 to f182 |
| Bounty on an own pilot | `spend` + `pay` | `liability:payable → expense:penalty`<br/>`asset:cash → liability:payable` | f183 to f184 |
| Collect a bounty on someone else | `earn` | `revenue:service → asset:cash` | f185 |
| Fine another player, or be fined by another faction. Only when it is paid | `collect` + `spend` | `revenue:support → asset:cash`<br/>`asset:cash → expense:penalty` | f186 to f187 |
| Apply for citizenship. Refused, `close` brings it back | `begin` + `spend` + `close` | `asset:cash → asset:restricted`<br/>`asset:restricted → expense:fee` | f188 to f190 |
| Sign a treaty, pay tribute | `spend` | `asset:cash → expense:other` | f191 |
| Receive tribute | `collect` | `revenue:support → asset:cash` | f192 |
| A pilot declares war and pays the fee | `spend` | `asset:cash → expense:other`<br/>`equity:contributed → expense:other` | f193 to f194 |
| Give to an empire, a pirate crew or station repairs | `spend` + `use` | `asset:cash → expense:aid`<br/>`asset:stock → expense:aid`<br/>`held:free → out:given` | f195 to f196 |

### Money and people

| What happened | Say | Moves | Ids |
|---|---|---|---|
| Owners or friends pay in | `collect` + `gain` | `equity:contributed → asset:cash`<br/>`equity:contributed → asset:stock`<br/>`in:given → held:free` | f197 to f198 |
| Declare and pay a distribution. To someone who paid in within the last week it is a loan that goes back | `apply` + `pay` | `liability:declared → equity:distributed`<br/>`asset:cash → liability:declared` | f199 to f200 |
| Borrow, owe interest, repay. `pledged` says what stands behind it | `collect` + `amend` + `spend` + `pay` | `liability:borrowed → asset:cash`<br/>`liability:interest → expense:interest`<br/>`asset:cash → liability:borrowed`<br/>`asset:cash → liability:interest` | f201 to f204 |
| Lend, earn interest, give up on it | `pay` + `earn` + `impair` | `asset:cash → asset:lent`<br/>`revenue:interest → asset:receivable`<br/>`asset:allowance → expense:credit` | f205 to f207 |
| Hold a deposit | `collect` | `liability:deposit → asset:cash` | f208 |
| Issue shares or notes | `collect` + `post` | `equity:contributed → asset:cash`<br/>`liability:borrowed → asset:cash`<br/>`holder:outstanding → holder:register` | f209 to f210 |
| A borrower you guaranteed stops paying | `spend` + `pay` | `liability:provision → expense:credit`<br/>`asset:cash → liability:provision` | f211 to f212 |
| The group ends. Cash is shared out. What nobody takes over is lost | `pay` + `lose` | `asset:cash → equity:distributed`<br/>`asset:plant → expense:loss`<br/>`held:service → out:lost` | f213 to f214 |
| Pay a pilot | `spend` + `pay` | `liability:payable → expense:labor`<br/>`asset:cash → liability:payable` | f215 to f216 |
| Give a ship or facility to a pilot. A related pilot gets a distribution, anyone else aid | `buy` + `close` | `asset:cash → asset:plant`<br/>`in:bought → held:service`<br/>`asset:plant → equity:distributed`<br/>`asset:plant → expense:aid`<br/>`held:service → out:given` | f217 to f219 |
| Pilots inside refuel from the faction tank | `move` | `asset:stock → asset:stock`<br/>`held:free → held:free` | f220 |
| Allies refuel for free | `use` | `asset:stock → expense:aid`<br/>`held:free → out:given` | f221 |
| Refuel for free at an ally. The fuel is unpriced | `gain` | `in:given → held:free` | f222 |
| A pilot works, travels, waits, is idle or offline | `work` | `time:available → time:work`<br/>`time:available → time:travel`<br/>`time:available → time:wait`<br/>`time:available → time:idle`<br/>`time:available → time:offline` | f223 |
| Tokens and dollars are used | `work` | `operator:budget → operator:spent`<br/>`operator:budget → operator:imputed` | f224 |
| A goal is reached. Without a record it is only claimed | `achieve` | `outcome:measured → outcome:achieved`<br/>`outcome:measured → outcome:claimed` | f225 to f226 |
| A due date is agreed | `amend` | `memo:contra → memo:due` | f227 |
| Work begins: a job, trip, shipment or order | `begin` + `close` | `memo:contra → memo:open`<br/>`memo:open → memo:contra` | f228 to f229 |
| Promise to pay or to deliver | `begin` | `memo:contra → memo:committed`<br/>`memo:contra → memo:promised`<br/>`memo:contra → memo:exposed` | f230 |

### Gaps and changes of the game

| What happened | Say | Moves | Ids |
|---|---|---|---|
| A count is higher than the books | `gap` | `equity:unidentified → asset:cash`<br/>`in:found → held:free` | surplus to f232 |
| A count is lower | `gap` | `asset:cash → equity:unidentified`<br/>`asset:stock → equity:unidentified`<br/>`held:free → out:missing` | shortfall to hole |
| The cause is found. A `gap` takes the place of the cash line. `of` names what it explains, and the event has the time of that | `earn` | `revenue:service → equity:unidentified` | f235 |
| Nobody finds the cause of a loss in time | `spend` + `lose` | `equity:unidentified → expense:shrinkage`<br/>`out:missing → out:lost` | f236 to f237 |
| A count is taken. Here it agrees | `count` | `memo:contra → memo:counted` | f238 |
| Nobody could count | `count` | `memo:contra → memo:unknown` | f239 |
| A debt is forgiven. A friend or an unknown party pays it in | `apply` | `revenue:gain → liability:payable`<br/>`equity:contributed → liability:borrowed` | f240 to f241 |
| The server says the result is uncertain. Say nothing until a record or a count settles it | nothing | none |  |
| Reset, rollback, new version. `void` takes back what the server rolled back. A new epoch begins with `open` | `spend` + `void` | `asset:cash → expense:fee`<br/>`expense:fee → asset:cash` | undone to rolled-back |
