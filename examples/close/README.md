# Stories for a close

Each folder holds a journal, a policy and `expect.json`: numbers that were worked out by hand from the [standard](../../STANDARD.md) before the program ran. [make.py](make.py) writes them all, and holds the arithmetic. [Statement](../../docs/statement.md) explains the pages.

```sh
gaiap close examples/close/station/journal.ndjson examples/close/station/policy.json
python3 examples/close/make.py
python3 tests/close.py
```

A folder with several reports names each one: `week-1.policy.json` goes with `week-1.expect.json`, and `expect.json` names the journal. Everything happens in an invented world: the faction Lantern, its stations Aurora and Borealis, its refinery Foundry and its mine Quarry, the carrier Kestrel, the buyer Vega.

## The basics

| Story | What happens |
|---|---|
| [station](station) | Four guests drink four water. The first table of the standard |
| [purchase-and-sale](purchase-and-sale) | Ten meals are bought, four are sold with a fee, six are tested against bids |
| [two-sites](two-sites) | Water moves between two own stations. Nothing is earned, and nothing appears or disappears |
| [rise-and-fall](rise-and-fall) | 100 cr too much one day, 100 cr too little the next. The sum is zero, and nothing is explained |
| [freight](freight) | One delivery as producer, carrier and buyer see it, and as one group sees it |
| [barter](barter) | Water for plates. The new goods take over the cost of the old ones |
| [losses](losses) | A raid, wear, a doubtful claim, a write-down, an insurer who has not answered |
| [capital](capital) | Shares, a loan with interest, a dividend that is half paid |
| [dues](dues) | Tax by quarter, a deposit, a fine, goods from an ally, a guarantee |
| [faction](faction) | Several purposes, places and pilots in one week, with hours and a result that was only told |
| [one-pilot](one-pilot) | The first evening of a pilot without a faction |
| [members](members) | What pilots paid in, took out, were paid and hold |
| [one-night](one-night) | Somebody pays in a lot of money an hour before the end: a new pilot, an owner, a friend who calls it insurance. All of it can go back |

## Time and reports

| Story | What happens |
|---|---|
| [two-weeks](two-weeks) | A second report, with what is known now about the first week |
| [better-week](better-week) | Why sales rose from 118 to 147 cr, and two weeks beside one |
| [late-receipt](late-receipt) | A receipt arrives after the cutoff. The report is issued again |
| [month](month) | A fourth week that looks at the three before |
| [habits](habits) | Which odd amounts repeat |
| [seen-and-not-said](seen-and-not-said) | Something was seen before the last report, and the report did not say it |
| [after-the-end](after-the-end) | What happened between the end and the cutoff |
| [paid-by-the-cutoff](paid-by-the-cutoff) | An old bill is paid after the end, in part, only in words, or lent out again. A friend pays a dear ship late |

## Goods and prices

| Story | What happens |
|---|---|
| [mixed-parcel](mixed-parcel) | Bought relics and found ones without a cost lie in one pool |
| [one-pool](one-pool) | One average cost for the whole group |
| [bid-less-fee](bid-less-fee) | A bid counts less the fee of its place |
| [stock-for-use](stock-for-use) | 1,000 plates, and 60 used in three weeks |
| [open-job](open-job) | A job that took ore and has delivered half. Somebody saw it on the game's list, or nobody did |
| [open-work](open-work) | What an open job will bring: too little, two products, nobody said what, waited too long |
| [stocktake](stocktake) | Counts that agree, differ, come late, are old, or were never made |
| [uncounted-tank](uncounted-tank) | Three oxygen that nobody counted decide the status |
| [typed-count](typed-count) | A count that somebody only typed in proves nothing |
| [fleet-list](fleet-list) | Three ships in the books, and a list that shows two |

## Friends and strangers

| Story | What happens |
|---|---|
| [friends](friends) | A related party pays a price that nobody else offers |
| [independent-price](independent-price) | The same sale beside bids of others: higher, lower, in steps, none |
| [old-stock](old-stock) | A friend pays 80 cr for plates that cost 80 cr and would bring 10. Without the friend the loss of 70 cr shows |
| [favors](favors) | Cheap goods from friends, followed until they are sold, used or lost |
| [both-ways](both-ways) | One party buys from the group and sells to it |
| [turned-round](turned-round) | Goods are sold and bought back within the limit |
| [strangers](strangers) | Buyers that the policy does not name |
| [dear-stranger](dear-stranger) | A ship for 500 cr that others offer for 90 cr, from a stranger and from a friend |
| [half-returned](half-returned) | A friend brings goods back: half of them for cash, before the bill is paid, as a gift, or for less |
| [owes-more-than-it-paid](owes-more-than-it-paid) | An outsider takes goods, a ship or a berth and owes for them. What did it ever pay before? Told as events |
| [sold-back](sold-back) | Somebody buys crates and sells them back for less: a friend, a stranger, somebody independent, or a friend that pays its bill after the end |

## Contracts

| Story | What happens |
|---|---|
| [promises](promises) | Every kind of open contract at once |
| [long-loans](long-loans) | Loans that wait: without a date, with a far date, with one cent a week |
| [loan-again](loan-again) | A loan is paid back and lent again |

## Purposes

| Story | What happens |
|---|---|
| [does-it-pay](does-it-pay) | Support alone, one guest, an order that still runs, a purpose that only feeds another: the word for each |
| [whose-loss](whose-loss) | An order loses its crates to a raid, a write-off, a buyer who never pays. Nobody typed which order |
| [forgotten-purpose](forgotten-purpose) | A pilot of the shop burns fuel and does not say what for. Another does it on the way out |
| [lost-without-a-price](lost-without-a-price) | Water that the shop mined for nothing is missing, raided, never counted, or sold for nobody. Others ask 6 cr for it |

## Doubt and status

| Story | What happens |
|---|---|
| [gaps](gaps) | Missing clocks, missing records, one receipt under two entries, names that the policy does not know |
| [no-record](no-record) | A sale without a record happened or did not. One receipt stands under two entries |
| [first-entry](first-entry) | An opening without a record: the debts are believed, the assets are not |
| [late-purse](late-purse) | Money of the start that somebody saw only on day 3 |
| [typed-away](typed-away) | A bill of 50 cr is taken back: with a note, with nothing, or with its own old receipt |
| [worst-of-both](worst-of-both) | One sale is open for two reasons: a friend paid too much, and nobody can show that it happened |
| [never-counted](never-counted) | Nobody ever counted the purse and the plates, and one sale has no record |
| [small-gaps](small-gaps) | Three small gaps, just above and just at the limit |
| [quiet-and-unsaid](quiet-and-unsaid) | A purpose where nothing happened, and a goal that nobody measured |

## Open entries and what follows from them

These stories are told as events, in `<part>.events.ndjson`. `gaiap book` makes the journals from them, and `python3 examples/close/make.py --book gaiap` writes those again.

| Story | What happens |
|---|---|
| [what-follows](what-follows) | Nobody can show an entry. Without it later goods cost more or less: from the pool, out of a job, in a raid |
| [without-a-time](without-a-time) | Nobody noted when it happened. Another moment changes the pool, a limit in days, or the price of others |
| [to-and-fro](to-and-fro) | Goods come back from their buyer or go back to their seller, and one of the two deals is open |
| [at-the-dock](at-the-dock) | Plates leave the hold of a docked ship, or go into it |
| [a-right](a-right) | A berth is bought, passed on, sold for less, or given back |
| [just-its-cost](just-its-cost) | A sale brings about what the goods had cost. Its result says little, but it decides whether anything was sold |
| [out-of-sight](out-of-sight) | Money waits in an order, plates travel, a job runs, a ship is built, a berth is rented. Nobody looks at it, somebody looks, or it is gone |

## Outsiders

| Story | What happens |
|---|---|
| [public-bridge](public-bridge) | From the lines of the books to the public counters |
| [shares-of-others](shares-of-others) | How much of the net assets belongs to holders who are no members |
