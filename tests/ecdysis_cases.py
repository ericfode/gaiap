"""What ecdysis wrote down, and the events it must become: one line for each account, then one story for each rule."""

STOCK = """
had 100000 cr wallet, 100000 cr treasury, 100 ore hold, 100 water hold, 9 water locker, 9 module hold, 100 fuel tank, 900 ore locker, 9 cell hold, 9 fuel shelf, 100 ore shelf, 100 water shelf, 100 fuel bunker, 500 cr asset:tax_prepayment
"""

RULES = """
spacemolt/abandon_mission | 500 cr wallet > expense:mission_penalty ; 2 water hold > expense:mission_forfeit | lose cause(forfeit) goods(water 2 hold:pilot-1) ; spend by(cash wallet:pilot-1 500) into(penalty:mission)
spacemolt/attack | 500 cr wallet > expense:combat | spend by(cash wallet:pilot-1 500) into(other:combat)
spacemolt/attack | 500 cr wallet > expense:casualty_or_disposal | lose cause(casualty) cash(wallet:pilot-1 500)
spacemolt_battle/self_destruct | 500 cr wallet > expense:casualty_or_disposal ; 2 water hold > expense:casualty_or_disposal | gap how(missing) goods(water 2 hold:pilot-1) cash(wallet:pilot-1 500)
spacemolt/attack | 2 water hold > expense:combat_ammo | begin trip:postgres:1 as(run) with(ship:pilot-1) ; use goods(water 2 hold:pilot-1) into(trip:postgres:1 supplies:ammo)
spacemolt/buy {"quantity_filled":5} | 500 cr wallet > expense:market_purchase | gap how(missing) cash(wallet:pilot-1 500)
spacemolt/buy {"item_id":"ore","quantity":20,"total_cost":42,"fills":[{"quantity":20,"price_each":2,"counterparty":"vega"}]} | 4200 cr wallet > expense:market_purchase ; 20 ore revenue:purchase_volume > hold | buy <vega> by(cash wallet:pilot-1 4200) goods(ore 20 hold:pilot-1)
spacemolt/distress_signal | 500 cr wallet > expense:exchange_or_service_fee | spend by(cash wallet:pilot-1 500) into(fee)
spacemolt/pay_bounty | 500 cr wallet > expense:tax_and_bounty | spend <empire> by(cash wallet:pilot-1 500) into(penalty:bounty)
spacemolt/prepay_tax | 500 cr wallet > asset:tax_prepayment | pay from(cash wallet:pilot-1 500) to(advance:tax tax-ahead empire 500)
spacemolt/prepay_tax | 500 cr asset:tax_prepayment > wallet | collect from(advance:tax tax-ahead empire 500) to(cash wallet:pilot-1 500)
observed | 500 cr liability:payable:tax_and_bounty > expense:tax_and_bounty | spend <empire> by(payable bounties empire 500) into(penalty:bounty)
observed | hears refueled_by {"sourceUsername":"vega","fuel":4} ; hears refueled_by {"sourceUsername":"kestrel","fuel":5} ; 9 fuel nobody > tank | gain <vega> how(given) goods(fuel 4 tank:pilot-1) ; gain <kestrel> how(given) goods(fuel 5 tank:pilot-1)
spacemolt_faction/prepay_tax | 500 cr treasury > asset:faction_tax_prepaid | pay from(cash treasury 500) to(advance:tax tax-ahead empire 500)
spacemolt/refuel | 500 cr wallet > expense:fuel_purchase | spend by(cash wallet:pilot-1 500) into(fuel)
spacemolt/refuel | args {"target":"vega"} ; 8 fuel tank > nobody | use <vega> goods(fuel 8 tank:pilot-1) into(aid)
spacemolt/repair | 500 cr wallet > expense:hull_repair ; 2 water hold > expense:hull_repair | spend by(cash wallet:pilot-1 500) into(upkeep:repair) ; use goods(water 2 hold:pilot-1) into(upkeep:repair)
spacemolt/install_mod, spacemolt/uninstall_mod, spacemolt_ship/refit_ship | 500 cr wallet > expense:hull_repair | spend by(cash wallet:pilot-1 500) into(fee:fitting)
spacemolt/install_mod | 1 module hold > expense:ship_fitting | move goods(module 1 hold:pilot-1) to(ship:pilot-1)
spacemolt/travel | 3 fuel tank > expense:fuel_burn | begin trip:postgres:1 as(run) with(ship:pilot-1) ; use goods(fuel 3 tank:pilot-1) into(trip:postgres:1 fuel)
spacemolt/refuel | 4 cell hold > expense:fuel_burn | begin trip:postgres:1 as(run) with(ship:pilot-1) ; use goods(cell 4 hold:pilot-1) into(trip:postgres:1 fuel)
spacemolt/use_item | 2 water hold > expense:consumables | begin trip:postgres:1 as(run) with(ship:pilot-1) ; use goods(water 2 hold:pilot-1) into(trip:postgres:1 supplies)
spacemolt/unload_passenger | 500 cr wallet > expense:passenger_refund | spend by(cash wallet:pilot-1 500) into(penalty:passengers)
spacemolt/jettison | 3 water hold > expense:casualty_or_disposal ; 3 water locker > shelf | move goods(water 3 locker:aurora:pilot-1) to(aurora) ; lose cause(jettison) goods(water 3 hold:pilot-1)
spacemolt/jettison, spacemolt_storage/jettison | 2 water hold > expense:casualty_or_disposal | lose cause(jettison) goods(water 2 hold:pilot-1)
spacemolt_citizenship/apply | 500 cr wallet > expense:citizenship_fee | spend <empire> by(cash wallet:pilot-1 500) into(fee:citizenship)
spacemolt_citizenship/withdraw | 700 cr expense:citizenship_fee > wallet | collect <empire> from(recovery:citizenship) to(cash wallet:pilot-1 700)
spacemolt_facility/buy_ship_license | 500 cr wallet > expense:ship_license | spend <empire> by(cash wallet:pilot-1 500) into(fee:license)
spacemolt_facility/personal_decorate | 500 cr wallet > expense:personal_quarters | spend by(cash wallet:pilot-1 500) into(other:quarters)
spacemolt_faction/create | 500 cr wallet > expense:faction_creation_fee | spend by(cash wallet:pilot-1 500) into(fee:founding)
spacemolt_intel/espionage | 500 cr wallet > expense:espionage | spend by(cash wallet:pilot-1 500) into(other:espionage)
spacemolt_salvage/insure | 500 cr wallet > expense:insurance_premium | begin cover:postgres:1 <insurer> as(prepaid) cash(wallet:pilot-1 500) dueMs(1800604860000)
spacemolt_salvage/service_prize | 2 water hold > expense:prize_service | use goods(water 2 hold:pilot-1) into(upkeep:prize)
spacemolt_ship/faction_personnel | 500 cr wallet > expense:crew_payroll | begin trip:postgres:1 as(run) with(ship:pilot-1) ; spend by(cash wallet:pilot-1 500) into(trip:postgres:1 labor:crew)
spacemolt_ship/treat_personnel | 500 cr wallet > expense:crew_medical | spend by(cash wallet:pilot-1 500) into(upkeep:crew)
spacemolt_shipping/pay_debt | 500 cr wallet > expense:shipping_debt | spend by(cash wallet:pilot-1 500) into(penalty:freight)
read | 2 water shelf > expense:station_mro_volume:aurora | use goods(water 2 aurora) into(upkeep:station)
read | 2 water shelf > expense:station_mro_variance_volume:aurora ; 3 ore shelf > expense:lockbox_shrinkage_volume:aurora ; 4 water hold > nobody ; 5 ore hold > expense:unclassified_volume | gap how(missing) goods(ore 3 aurora, ore 5 hold:pilot-1, water 2 aurora, water 4 hold:pilot-1)
read | 500 cr wallet > expense:unclassified ; 400 cr treasury > expense:faction_treasury_unattributed | gap how(missing) cash(wallet:pilot-1 500, treasury 400)
spacemolt/accept_mission, spacemolt_shipping/deliver, mission_completed | 2 water hold > expense:cogs_volume | use goods(water 2 hold:pilot-1) into(goods)
mission_completed | 2 water hold > stock:carried_freight:pilot-1 | use goods(water 2 hold:pilot-1) into(goods)
spacemolt_shipping/return | 2 water hold > stock:carried_freight | use goods(water 2 hold:pilot-1) into(goods)
spacemolt/accept_mission | 700 cr revenue:mission_or_bounty > wallet | earn services(mission) by(cash wallet:pilot-1 700)
spacemolt/attack, spacemolt/hunt, spacemolt_battle/reload, spacemolt_battle/stance, spacemolt_battle/target, spacemolt_battle/retreat, spacemolt_battle/advance | 700 cr revenue:mission_or_bounty > wallet | earn services(bounty) by(cash wallet:pilot-1 700)
spacemolt_battle/engage | hears pirate_destroyed {"creditsEarned":5} ; 700 cr revenue:mission_or_bounty > wallet | earn services(bounty) by(cash wallet:pilot-1 700)
spacemolt_shipping/deliver | 700 cr revenue:mission_or_bounty > wallet | earn services(freight) by(cash wallet:pilot-1 700)
spacemolt_shipping/deliver {"shipment_id":"s1","contract":{"carrier_payout":12,"reserve_bonus":2}} | 1200 cr revenue:mission_or_bounty > wallet | collect <reserve> from(support) to(cash wallet:pilot-1 200) ; earn services(freight) by(cash wallet:pilot-1 1000)
spacemolt/interact_poi | 700 cr revenue:exploration > wallet | earn services(exploration) by(cash wallet:pilot-1 700)
spacemolt_arena/accept | 700 cr revenue:arena_prize > wallet | earn services(arena) by(cash wallet:pilot-1 700)
spacemolt/unload_passenger | 700 cr revenue:passenger_fare > wallet | earn <citizens> services(fare) by(cash wallet:pilot-1 700)
spacemolt/unload_passenger {"fare_collected":11,"reserve_bonus":1} | 1200 cr revenue:passenger_fare > wallet | collect <reserve> from(support) to(cash wallet:pilot-1 100) ; earn <citizens> services(fare) by(cash wallet:pilot-1 1100)
spacemolt_salvage/scrap | 700 cr revenue:salvage_scrap > wallet | earn <salvage-yard> services(salvage) by(cash wallet:pilot-1 700)
spacemolt_salvage/sell | 700 cr revenue:market_sale > wallet | earn <salvage-yard> services(salvage) by(cash wallet:pilot-1 700)
read | 700 cr revenue:insurance_payout > wallet | collect <insurer> from(recovery:insurance) to(cash wallet:pilot-1 700)
spacemolt_battle/self_destruct | 700 cr revenue:insurance_payout > wallet | gap how(found) cash(wallet:pilot-1 700)
read | 700 cr revenue:unclassified > wallet ; 600 cr revenue:faction_treasury_unattributed > treasury | gap how(found) cash(wallet:pilot-1 700, treasury 600)
read | 3 ore nobody > hold ; 2 water revenue:unclassified_volume > hold | gap how(found) goods(ore 3 hold:pilot-1, water 2 hold:pilot-1)
read | 20 ore hold > nobody ; 20 ore nobody > locker | move goods(ore 20 hold:pilot-1) to(locker:aurora:pilot-1)
spacemolt/mine | 3 ore revenue:extraction_volume > hold | gain how(mined) goods(ore 3 hold:pilot-1)
spacemolt/interact_poi | 3 ore revenue:exploration > hold ; 2 water revenue:arena_prize > hold ; 1 module revenue:mission_reward > hold | gain how(given) goods(module 1 hold:pilot-1, ore 3 hold:pilot-1, water 2 hold:pilot-1)
spacemolt_salvage/loot | 3 ore revenue:combat_salvage > hold | gain how(looted) goods(ore 3 hold:pilot-1)
spacemolt_salvage/scrap | 3 ore revenue:salvage_scrap > hold | gain how(salvaged) goods(ore 3 hold:pilot-1)
spacemolt_storage/deposit | 2 water hold > shelf ; 3 ore hold > stock:self_transfer:aurora ; 1 fuel tank > bunker | move goods(fuel 1 tank:pilot-1) to(bunker:aurora) ; move goods(ore 3 hold:pilot-1) to(locker:aurora:pilot-1) ; move goods(water 2 hold:pilot-1) to(aurora)
spacemolt_storage/deposit | 500 cr wallet > asset:transfer_control_out:treasury ; 400 cr wallet > asset:treasury_clearing | move cash(wallet:pilot-1 900) to(treasury)
spacemolt_storage/deposit | 500 cr treasury > asset:faction_treasury:kestrel | move cash(treasury 500) to(treasury:kestrel)
spacemolt_storage/deposit | 500 cr wallet > asset:transfer_control_out:fleet | begin gift:postgres:1 as(parcel) cash(wallet:pilot-1 500)
spacemolt_storage/deposit | args {"target":"pilot-2","item_id":"water","quantity":2} ; 2 water hold > stock:gift_transit:aurora | begin gift:postgres:1 as(parcel) goods(water 2 hold:pilot-1)
spacemolt_transfer/trade_offer | 2 water hold > stock:fleet_trade_transit:aurora | begin gift:postgres:1 as(parcel) goods(water 2 hold:pilot-1)
spacemolt_storage/withdraw | 700 cr asset:transfer_control_in:treasury > wallet | move cash(treasury 700) to(wallet:pilot-1)
spacemolt_drone/deploy | 2 water hold > stock:drone_field ; 3 ore hold > stock:drone_bay | move goods(ore 3 hold:pilot-1) to(drone-bays) ; move goods(water 2 hold:pilot-1) to(drones-out)
spacemolt_ship/buy_listed_ship | with {"outcome":"refused"} ; 500 cr wallet > expense:market_purchase | gap how(missing) cash(wallet:pilot-1 500)
spacemolt_ship/place_ship_buy_order | 500 cr wallet > asset:ship_buy_order_escrow | begin ship-bids as(bid) cash(wallet:pilot-1 500)
spacemolt_faction_commerce/create_buy_order | 500 cr treasury > asset:escrow:faction | begin bids:faction as(bid) cash(treasury 500)
spacemolt_market/create_buy_order {"item_id":"water","quantity":5,"price_each":9,"listing_fee":1,"fills":[{"quantity":5,"price_each":9,"counterparty":"vega"}]} | 4600 cr wallet > expense:market_purchase ; 5 water revenue:purchase_volume > locker | buy <vega> by(cash wallet:pilot-1 4500) goods(water 5 locker:aurora:pilot-1) ; spend by(cash wallet:pilot-1 100) into(fee:listing)
spacemolt_faction_commerce/create_sell_order {"item_id":"water","order_id":"a1","quantity":5,"price_each":30,"total_earned":90,"quantity_filled":3,"quantity_listed":2} | 9000 cr revenue:market_sale > treasury ; 2 water shelf > stock:faction_market_escrow:aurora ; 3 water shelf > expense:cogs_volume | sell goods(water 3 aurora) by(cash treasury 9000) ; begin asks:aurora:faction as(ask) goods(water 2 aurora)
spacemolt_faction_commerce/create_buy_order {"item_id":"ore","quantity":5,"quantity_filled":5,"total_spent":13,"fills":[{"quantity":2,"price_each":2,"counterparty":"vega"},{"quantity":3,"price_each":3,"counterparty":"kestrel"}]} | 1300 cr treasury > expense:market_purchase ; 5 ore revenue:purchase_volume > shelf | buy <vega> by(cash treasury 400) goods(ore 2 aurora) ; buy <kestrel> by(cash treasury 900) goods(ore 3 aurora)
spacemolt_market/create_sell_order {"item_id":"water","order_id":"a1","quantity":5,"total_earned":90,"quantity_filled":3,"quantity_listed":2} | 9000 cr revenue:market_sale > wallet ; 5 water hold > expense:cogs_volume ; 4 water expense:cogs_volume > asks | sell goods(water 3 hold:pilot-1) by(cash wallet:pilot-1 9000) ; begin asks:aurora:pilot-1 as(ask) goods(water 2 hold:pilot-1) ; gap how(found) goods(water 2 asks:aurora:pilot-1)
spacemolt_market/modify_order | 500 cr wallet > expense:market_purchase | begin bids:pilot-1 as(bid) cash(wallet:pilot-1 500)
spacemolt_market/modify_order | 500 cr treasury > expense:market_purchase | begin bids:faction as(bid) cash(treasury 500)
spacemolt_market/modify_order | 2 water hold > expense:cogs_volume ; 1 water locker > expense:cogs_volume | begin asks:aurora:pilot-1 as(ask) goods(water 2 hold:pilot-1, water 1 locker:aurora:pilot-1)
spacemolt_market/modify_order | 7 water hold > expense:cogs_volume ; 2 water expense:cogs_volume > asks | begin asks:aurora:pilot-1 as(ask) goods(water 2 hold:pilot-1) ; gap how(missing) goods(water 5 hold:pilot-1)
spacemolt_market/create_sell_order {"item_id":"water","order_id":"a1","quantity":2} | 2 water hold > expense:cogs_volume ; 3 water nobody > locker ; 3 ore nobody > asks ; 5 water shelf > bunker | move goods(water 5 aurora) to(bunker:aurora) ; begin asks:aurora:pilot-1 as(ask) goods(water 2 hold:pilot-1) ; gap how(found) goods(ore 3 asks:aurora:pilot-1, water 3 locker:aurora:pilot-1)
spacemolt_market/create_sell_order {"item_id":"water","order_id":"a1","quantity":10,"price_each":5,"quantity_listed":7,"fills":[{"quantity":2,"price_each":6,"counterparty":"vega"},{"quantity":1,"price_each":5,"counterparty":"kestrel"}]} | 1700 cr revenue:market_sale > wallet ; 10 water hold > expense:cogs_volume | sell <vega> goods(water 2 hold:pilot-1) by(cash wallet:pilot-1 1200) ; sell <kestrel> goods(water 1 hold:pilot-1) by(cash wallet:pilot-1 500) ; begin asks:aurora:pilot-1 as(ask) goods(water 7 hold:pilot-1)
spacemolt/use_item | 1 cell hold > expense:consumables ; 5 water revenue:consumable_yield > hold ; 1 ore hold > nobody | begin job:postgres:1 as(job) goods(cell 1 hold:pilot-1) makes(water 5) ; yield job:postgres:1 used(cell 1 job:postgres:1) goods(water 5 hold:pilot-1) final(yes) ; gap how(missing) goods(ore 1 hold:pilot-1)
spacemolt/refuel {"fuel":40,"item_id":"cell","cells_used":4} | 4 cell hold > expense:fuel_burn ; 40 fuel revenue:purchase_volume > tank ; 1 water hold > nobody | begin job:postgres:1 as(job) goods(cell 4 hold:pilot-1) makes(fuel 40) ; yield job:postgres:1 used(cell 4 job:postgres:1) goods(fuel 40 tank:pilot-1) final(yes) ; gap how(missing) goods(water 1 hold:pilot-1)
spacemolt/craft {"labor":1.5,"produces":[{"item_id":"module","quantity":1}],"outputs":[{"item_id":"module","quantity":1}],"consumed":[{"item_id":"ore","quantity":2}],"recipe_id":"make-module"} | 150 cr wallet > expense:facility_labor:aurora ; 1 module revenue:crafting_output > hold ; 2 ore hold > expense:craft_input | begin job:postgres:1 as(job) goods(ore 2 hold:pilot-1) cash(wallet:pilot-1 150) makes(module 1) ; spend by(escrow job:postgres:1 150) into(job:postgres:1 fee) ; yield job:postgres:1 used(ore 2 job:postgres:1) goods(module 1 hold:pilot-1) final(yes)
spacemolt/sell | 700 cr nobody > wallet ; 7 ore hold > nobody ; in postgres:N|v2 ; 700 cr revenue:market_sale > nobody ; 7 ore nobody > expense:cogs_volume | sell goods(ore 7 hold:pilot-1) by(cash wallet:pilot-1 700)
read | 1 ore nobody > hold ; in station-storage:aurora:postgres:N ; 5 ore nobody > shelf ; in foreign_storage_count:station-storage:aurora:postgres:N ; 5 ore shelf > nobody | gap how(found) goods(ore 1 hold:pilot-1)
observed | hears ship_commission_complete {"commissionId":"c9","shipClass":"scout","baseId":"borealis"} | open plant(ship:c9 scout ?)
ship_lost | hears pirate_destroyed {"creditsEarned":50} ; hears player_died {"cause":"pirate","cloneCost":5,"insurancePayout":200} ; 24500 cr revenue:insurance_payout > wallet ; 40 fuel tank > expense:casualty_or_disposal | lose <pirates> cause(pirate) plant(ship:pilot-1) goods(fuel 40 tank:pilot-1) cash(wallet:pilot-1 500) ; gain <reserve> plant(ship:pilot-1:2 ship) how(given) ; collect <insurer> from(recovery:insurance) to(cash wallet:pilot-1 20000) ; earn services(bounty) by(cash wallet:pilot-1 5000)
spacemolt_faction_admin/post_mission | 500 cr wallet > asset:faction_mission_escrow ; 2 water hold > stock:faction_mission_escrow | begin mission:postgres:1 as(reserve) goods(water 2 hold:pilot-1) cash(wallet:pilot-1 500)
spacemolt_shipping/post | 500 cr wallet > asset:shipping_escrow ; 2 water hold > stock:shipping_transit:aurora | begin shipment:postgres:1 as(parcel) goods(water 2 hold:pilot-1) cash(wallet:pilot-1 500)
spacemolt_shipping/accept | 3 ore stock:carried_freight > hold | begin carried:postgres:1 as(custody) goods(ore 3)
spacemolt_ship/commission_ship | args {"id":"hauler"} ; 500 cr wallet > asset:ship_commission | begin commission:postgres:1 as(build) cash(wallet:pilot-1 500)
spacemolt_facility/build | 500 cr wallet > asset:ppe:facilities:aurora | buy plant(facility:postgres:1 facility) by(cash wallet:pilot-1 500)
spacemolt_facility/found_station {"base_id":"dusk"} | 500 cr wallet > asset:ppe:bases | buy plant(station:dusk station) by(cash wallet:pilot-1 500)
spacemolt_facility/deploy_claim_beacon | 2 water hold > asset:ppe_materials:bases | begin build:station:aurora as(build) ; use goods(water 2 hold:pilot-1) into(build:station:aurora) ; yield build:station:aurora plant(station:aurora station) final(yes)
spacemolt/sell {"item_id":"water","quantity_sold":100,"total_earned":60} | legs cr wallet 5950 revenue:market_sale -6000 expense:exchange_or_service_fee 50 ; 100 water hold > expense:cogs_volume ; 4 ore hold > expense:cogs_volume | sell goods(water 100 hold:pilot-1) by(cash wallet:pilot-1 6000) ; spend by(cash wallet:pilot-1 50) into(fee) ; gap how(missing) goods(ore 4 hold:pilot-1)
spacemolt/sell {"item_id":"water","fills":[{"quantity":1,"price_each":2,"counterparty":"vega"},{"quantity":1,"price_each":2,"counterparty":"kestrel"}]} | 3 ore nobody > hold | gap how(found) goods(ore 3 hold:pilot-1)
spacemolt/sell {"item_id":"water","quantity_sold":100,"fills":[{"quantity":60,"price_each":0.6,"counterparty":"vega"},{"quantity":40,"price_each":0.75,"source":"[KST] Kestrel Lines","counterparty":"clerk"}]} | hears exchange_fill {"factionOrder":true,"side":"sell","itemId":"ore","quantity":3,"priceEach":4,"counterpartyPilotId":"kestrel"} ; 6600 cr revenue:market_sale > wallet ; 1200 cr revenue:market_sale > treasury ; 100 water hold > expense:cogs_volume ; 3 ore shelf > expense:cogs_volume | sell <vega> goods(water 60 hold:pilot-1) by(cash wallet:pilot-1 3600) ; sell <KST> goods(water 40 hold:pilot-1) by(cash wallet:pilot-1 3000) ; sell <kestrel> goods(ore 3 aurora) by(cash treasury 1200)
spacemolt/sell {"item_id":"ore","quantity_sold":2,"total_earned":10,"fills":[{"quantity":2,"price_each":4,"reserve_bonus":2,"counterparty":"vega"}]} | 1000 cr revenue:market_sale > wallet ; 2 ore hold > expense:cogs_volume | sell <vega> goods(ore 2 hold:pilot-1) by(cash wallet:pilot-1 800) ; collect <reserve> from(support) to(cash wallet:pilot-1 200)
spacemolt/sell {"results":[{"item_id":"ore","quantity_sold":10,"total_earned":20},{"item_id":"water","quantity_sold":10,"total_earned":30}]} | 5000 cr revenue:market_sale > wallet ; 10 ore hold > expense:cogs_volume ; 10 water hold > expense:cogs_volume | sell goods(ore 10 hold:pilot-1) by(cash wallet:pilot-1 2000) ; sell goods(water 10 hold:pilot-1) by(cash wallet:pilot-1 3000)
spacemolt/sell {"item_id":"ore","quantity_sold":4,"total_earned":10,"fills":[{"quantity":1,"price_each":3,"counterparty":"vega"},{"quantity":2,"price_each":3,"counterparty":"vega"}]} | 1000 cr revenue:market_sale > wallet ; 4 ore hold > expense:cogs_volume | sell <vega> goods(ore 4 hold:pilot-1) by(cash wallet:pilot-1 1000)
spacemolt/buy {"item_id":"ore","quantity":30,"fills":[{"quantity":20,"price_each":2,"counterparty":"vega"},{"quantity":10,"price_each":2,"counterparty":"kestrel"}]} | 6100 cr wallet > expense:market_purchase ; 30 ore revenue:purchase_volume > hold | buy <vega> by(cash wallet:pilot-1 4067) goods(ore 20 hold:pilot-1) ; buy <kestrel> by(cash wallet:pilot-1 2033) goods(ore 10 hold:pilot-1)
spacemolt_transfer/trade_accept {"from_player_id":"pilot-1","to_player_id":"vega"} | 5 ore hold > expense:player_trade_volume ; 2 water revenue:player_trade_volume > hold | buy <vega> give(ore 5 hold:pilot-1) goods(water 2 hold:pilot-1)
spacemolt/dock | hears passenger_arrivals {"delivered":1,"fareCollected":11} ; 1100 cr revenue:passenger_fare > wallet | earn <citizens> services(fare) by(cash wallet:pilot-1 1100)
spacemolt/sell {"results":[{"item_id":"ore","quantity_sold":200},{"item_id":"water","quantity_sold":10,"success":false}]} | 2000 cr revenue:market_sale > wallet | sell goods(ore 200 locker:aurora:pilot-1) by(cash wallet:pilot-1 2000)
spacemolt/buy {"fills":[{"quantity":1,"price_each":12,"counterparty":"kestrel"}],"item_id":"module","quantity":1,"total_cost":12} | with {"uncertain":true} ; 1200 cr wallet > expense:market_purchase ; 1 module revenue:purchase_volume > hold | buy <kestrel> by(cash wallet:pilot-1 1200) goods(module 1 hold:pilot-1)
spacemolt/distress_signal | 400 cr treasury > expense:market_purchase ; in postgres:N|v2 ; 400 cr expense:market_purchase > expense:exchange_or_service_fee | spend by(cash treasury 400) into(fee)
spacemolt_storage/deposit | legs ore hold -5 locker -3 shelf 6 bunker 2 | move goods(ore 5 hold:pilot-1, ore 1 locker:aurora:pilot-1) to(aurora) ; move goods(ore 2 locker:aurora:pilot-1) to(bunker:aurora)
read | legs cr wallet 500 treasury 200 | gap how(found) cash(wallet:pilot-1 500, treasury 200)
read | legs ore hold -5 nobody -2 expense:consumables 3 locker 4 | move goods(ore 2 hold:pilot-1) to(locker:aurora:pilot-1) ; begin trip:postgres:1 as(run) with(ship:pilot-1) ; use goods(ore 3 hold:pilot-1) into(trip:postgres:1 supplies) ; gap how(found) goods(ore 2 locker:aurora:pilot-1)
nobody read | 5 fuel shelf > expense:fuel_burn | nobody use goods(fuel 5 aurora) into(fuel)
spacemolt/scan | args {"target":"pilot-2"} ; 8 fuel tank > nobody | gap how(missing) goods(fuel 8 tank:pilot-1)
"""

ORE_RUN = """
book aurora 0 {"observedAtByItem":[{"itemId":"ore","atMs":1799999999995}],"bids":[{"itemId":"ore","priceCenti":300,"qty":40},{"itemId":"ore","priceCenti":310,"qty":7,"source":"[LANTERN] Lantern Works"},{"itemId":"ore","priceCenti":0,"qty":5},{"itemId":"ore","priceCenti":280,"qty":0},{"itemId":"scrap","priceCenti":70,"qty":3}],"asks":[{"itemId":"ore","priceCenti":400,"qty":9},{"itemId":"fuel","priceCenti":45,"qty":50}]}
book foundry 0 {"asks":[{"itemId":"ore","priceCenti":500,"qty":2}]}
order feed {"title":"Feed Aurora","kind":"upkeep","flows":[{"resourceId":"item:aurora:bunker_fuel","unitsPerHr":-4},{"resourceId":"item:quarry:ore","unitsPerHr":-0.5}]}
order trade {"title":"Bring \\"1.5\\" ore","kind":"logistics","parent":"feed","pilots":2,"credits":50000,"flows":[{"resourceId":"item:aurora:ore","unitsPerHr":2.5},{"resourceId":"item:foundry:ore","unitsPerHr":-9}],"made":[["incumbent",-90,-60],["draft",900],["incumbent",1800,1800]]}
order wait {"title":"","given":-7200}
order root {"status":"archived","given":-7200,"ended":-3600}
order branch {"status":"archived","parent":"root","given":-7200,"ended":-3600}
order leaf {"parent":"branch"}
order short {"status":"archived","pilots":4,"ended":1800}
order brief {"status":"archived","pilots":1,"ended":1800}
order done {"status":"archived","given":-7200,"ended":-3600}
order dream {"status":"draft","pilots":2,"made":[["draft",0],["draft",-60]]}
had 90 fuel tank, 1 round hold, 1 ice hold, 9000 cr wallet, 9000 cr treasury, 9 ore shelf, 2 ore locker, 5 fuel bunker, 1 drone stock:drone_bay, 1 drone stock:drone_field, 300 cr asset:cash:restricted_reserve, 3 ore stock:shipping_transit:aurora
30 read @borealis
60 spacemolt/buy @borealis {"item_id":"ore","quantity":20,"fills":[{"quantity":20,"price_each":2,"counterparty":"vega"}]}
  4000 cr wallet > expense:market_purchase
  20 ore revenue:purchase_volume > hold
300 spacemolt/mine @-
  1 round hold > expense:combat_ammo
  8 fuel tank > expense:fuel_burn
  700 cr wallet > expense:crew_payroll
  4 gas revenue:extraction_volume > hold
  1 ice revenue:extraction_volume > hold
  2 plate revenue:combat_salvage > hold
900 spacemolt_storage/deposit
  19 ore hold > shelf
1200 spacemolt/refuel #odd
  500 cr wallet > expense:fuel_purchase
  10 fuel revenue:purchase_volume > tank
1250 spacemolt/sell {"item_id":"ore","quantity_sold":1,"fills":[{"quantity":1,"price_each":3,"source":"[LANTERN] Lantern Works","counterparty":"clerk"}]}
  300 cr revenue:market_sale > wallet
  1 ore hold > expense:cogs_volume
  500 cr wallet > expense:tax_and_bounty
  700 cr revenue:passenger_fare > wallet
1300 spacemolt_facility/job_add {"job_id":"j1","recipe_id":"grow","escrowed":{"labor":1,"inputs":[{"item_id":"ore","quantity":1}]},"produces":[{"item_id":"ore","quantity":3}]}
  100 cr treasury > expense:facility_labor:aurora
  1 ore shelf > stock:craft_wip:aurora
1400 spacemolt_facility/job_add {"job_id":"j2","recipe_id":"split","escrowed":{"inputs":[{"item_id":"ore","quantity":2}]},"produces":[{"item_id":"steel","quantity":1},{"item_id":"slag","quantity":1}]}
  2 ore shelf > stock:craft_wip:aurora
1500 spacemolt_facility/job_add @dawn {"job_id":"j3","recipe_id":"pump","escrowed":{"labor":1},"produces":[{"item_id":"water","quantity":1},{"item_id":"steam","quantity":0}]}
  100 cr treasury > expense:facility_labor:aurora
1600 read
"""

ORE_POLICY = """
period fromMs(-0.001) toMs(3599.999) knownByMs(3600)
purposes id(branch) parent(root) title(branch) level(order) aim(earn) plan() revisions(1 -7200 -7200 active lantern-leader branch-r1 ?, 2 -3600 -3600 closed lantern-leader branch-r1 ?)
purposes id(brief) parent(?) title(brief) level(order) aim(earn) plan() revisions(1 0 0 active lantern-leader brief-r1 ?, 2 1800 1800 closed lantern-leader brief-r1 ?)
purposes id(dream) parent(?) title(dream) level(order) aim(earn) plan() revisions(1 0 0 paused lantern-leader dream-r2 ?)
purposes id(feed) parent(?) title(Feed Aurora) level(standing) aim(support) plan() revisions(1 0 0 active lantern-leader feed-r1 ?)
purposes id(leaf) parent(branch) title(leaf) level(order) aim(earn) plan() revisions(1 0 0 active lantern-leader leaf-r1 ?)
purposes id(odd) parent(?) title(odd) level(order) aim(support)
purposes id(root) parent(?) title(root) level(order) aim(earn) plan() revisions(1 -7200 -7200 active lantern-leader root-r1 ?, 2 -3600 -3600 closed lantern-leader root-r1 ?)
purposes id(short) parent(?) title(short) level(order) aim(earn) plan(hours 2) revisions(1 0 0 active lantern-leader short-r1 ?, 2 1800 1800 closed lantern-leader short-r1 ?)
purposes id(trade) parent(feed) title(Bring "1.5" ore) level(order) aim(move) plan(hours 2, units:ore 5) revisions(1 -60 -60 active lantern-leader trade-r1 50000, 2 1800 1800 active lantern-leader trade-r3 50000)
purposes id(wait) parent(?) title(wait) level(order) aim(earn) plan() revisions(1 -7200 -7200 active lantern-leader wait-r1 ?)
uses item(fuel) place(aurora) designation(supply)
uses item(ore) place(foundry) designation(supply)
uses item(ore) place(quarry) designation(supply)
quotes item(fuel) place(aurora) side(ask) price(45) depth(50) atMs(0)
quotes item(ore) place(aurora) side(ask) price(400) depth(9) atMs(-0.005)
quotes item(ore) place(aurora) side(bid) price(300) depth(40) atMs(-0.005)
quotes item(ore) place(foundry) side(ask) price(500) depth(2) atMs(0)
ways id(carry:ore:borealis:aurora) gives(ore aurora 20) needs(fuel borealis 6, ore borealis 20) fees(500) ship(hauler) hoursMs(428572)
ways id(fetch:gas:aurora) gives(gas aurora 4) needs(fuel aurora 2) fees(100) ship(hauler) hoursMs(85715)
places id(aurora) parent(dawn) kind(station)
places id(borealis) parent(dawn) kind(station)
places id(bunker:aurora) parent(aurora) kind(storage)
places id(dawn) parent(?) kind(station)
places id(drone-bays) parent(?) kind(ship)
places id(drones-out) parent(?) kind(ship)
places id(elsewhere) parent(?) kind(unknown)
places id(foundry) parent(?) kind(station)
places id(hold:pilot-1) parent(aurora) kind(ship)
places id(locker:aurora:pilot-1) parent(aurora) kind(storage)
places id(prior-cash) parent(?) kind(account)
places id(quarry) parent(?) kind(station)
places id(tank:pilot-1) parent(aurora) kind(ship)
places id(treasury) parent(?) kind(account)
places id(wallet:pilot-1) parent(?) kind(account)
parties id(citizens) kind(autonomous)
parties id(empire) kind(authority)
parties id(pilot-1) kind(member)
parties id(pilot-2) kind(member)
parties id(pilot-3) kind(member)
parties id(vega) kind(independent)
"""

TWO_HOURS = """
cut 1 2
row game_epochs {"epoch_id":"epoch:1.1.0:2","started_at_ms":1799999999000}
row game_epochs {"epoch_id":"epoch:1.2.0:3","started_at_ms":1800000009000}
book aurora 0 {"bids":[{"itemId":"ore","priceCenti":300,"qty":40}],"asks":[{"itemId":"ore","priceCenti":900,"qty":1}]}
book aurora 3700 {"bids":[{"itemId":"ore","priceCenti":250,"qty":30}]}
order trade {"flows":[{"resourceId":"item:aurora:ore","unitsPerHr":2}]}
order patrol {"kind":"defense","pilots":2}
had 100 ore hold, 20 water hold
60 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":6,"price_each":5,"counterparty":"vega"},{"quantity":4,"price_each":6,"counterparty":"kestrel"}]}
  5400 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
90 spacemolt/sell {"item_id":"ore","quantity_sold":2,"fills":[{"quantity":2,"price_each":50,"counterparty":"pilot-2"}]}
  10000 cr revenue:market_sale > wallet
  2 ore hold > expense:cogs_volume
120 spacemolt/sell
  9000 cr revenue:market_sale > wallet
  3 ore hold > expense:cogs_volume
  3 water hold > expense:cogs_volume
150 spacemolt/sell
  4 ore hold > expense:cogs_volume
180 spacemolt_transfer/trade_offer {"trade_id":"t1"}
  args {"target":"vega","offer_items":[{"item_id":"ore","quantity":5}],"request_items":[],"offer_credits":0,"request_credits":30}
210 observed
  hears trade_complete {"tradeId":"t1"}
  5 ore hold > nobody
  3000 cr nobody > wallet
240 spacemolt/sell {"item_id":"water","quantity_sold":10}
  5 cr revenue:market_sale > wallet
  10 water hold > expense:cogs_volume
3660 spacemolt/sell {"item_id":"ore","quantity_sold":5,"fills":[{"quantity":5,"price_each":1,"counterparty":"vega"}]}
  500 cr revenue:market_sale > wallet
  5 ore hold > expense:cogs_volume
hour 0 pilot-1 trade 1800 1800
hour 0 pilot-1 trade 3600 3600
hour 1 pilot-1 trade 3600 3600
hour 1 pilot-2 trade 3600 0
"""

SECOND_POLICY = """
period fromMs(3599.999) toMs(7199.999) knownByMs(7200)
prior fromMs(-0.001) toMs(3599.999) knownByMs(3600)
purposes id(patrol) parent(?) title(patrol) level(order) aim(defend) plan(hours 2) revisions(1 0 0 active lantern-leader patrol-r1 ?)
purposes id(trade) parent(?) title(trade) level(order) aim(earn) plan(units:ore 4) revisions(1 0 0 active lantern-leader trade-r1 ?)
quotes item(ore) place(aurora) side(bid) price(250) depth(30) atMs(3700)
quotes item(ore) place(aurora) side(sold) price(560) depth(15) atMs(210)
"""

CASES = """
== two buyers whose parts do not add up stay one sale without a name
had 105 water hold
60 spacemolt/sell {"item_id":"water","quantity_sold":100,"fills":[{"quantity":60,"price_each":0.5,"counterparty":"vega"},{"quantity":40,"price_each":0.5,"counterparty":"kestrel"}]}
  6000 cr revenue:market_sale > wallet
  100 water hold > expense:cogs_volume
120 spacemolt/sell {"item_id":"water","quantity_sold":5,"fills":[{"quantity":2,"price_each":1,"counterparty":"vega"},{"quantity":2,"price_each":1,"counterparty":"kestrel"}]}
  400 cr revenue:market_sale > wallet
  5 water hold > expense:cogs_volume
= 60 sell goods(water 100 hold:pilot-1) by(cash wallet:pilot-1 6000)
= 120 sell goods(water 5 hold:pilot-1) by(cash wallet:pilot-1 400)
? 60 wallet:pilot-1: one answer names several partners, and their parts do not add up: 6400
== a purchase whose sellers name no price
had 10000 cr wallet
60 spacemolt/buy {"item_id":"ore","quantity":5,"quantity_filled":5,"total_spent":13,"fills":[{"quantity":2,"counterparty":"vega"},{"quantity":3,"counterparty":"kestrel"}]}
  1300 cr wallet > expense:market_purchase
  5 ore revenue:purchase_volume > hold
= 60 buy by(cash wallet:pilot-1 1300) goods(ore 5 hold:pilot-1)
? 60 wallet:pilot-1: one answer names several partners, and their parts do not add up: 1300
== two goods sold for one sum share it by what they would bring
had 10 ore hold, 10 water hold
book aurora 0 {"bids":[{"itemId":"ore","qty":"100","priceCenti":"200"},{"itemId":"water","qty":"100","priceCenti":"600"}],"asks":[]}
60 spacemolt/sell {"total_earned":40}
  4000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
  10 water hold > expense:cogs_volume
= 60 sell goods(ore 10 hold:pilot-1 2000, water 10 hold:pilot-1 6000) basis(estimated) note(one price for several goods, shared by what each would bring) by(cash wallet:pilot-1 4000)
== goods that only the answer names: bought ones go to the locker, sold ones leave the hold
had 9000 cr wallet, 4 water hold
60 spacemolt/buy {"quantity_filled":5}
  args {"id":"ore","quantity":5}
  1000 cr wallet > expense:market_purchase
120 spacemolt/sell {"quantity_sold":4}
  args {"id":"water"}
  2000 cr revenue:market_sale > wallet
= 60 buy by(cash wallet:pilot-1 1000) goods(ore 5 locker:aurora:pilot-1)
= 120 sell goods(water 4 hold:pilot-1) by(cash wallet:pilot-1 2000)
== a sale whose goods nobody names is a question
had 100 ore hold
60 spacemolt/sell
  700 cr revenue:market_sale > wallet
= 60 earn services(sale) by(cash wallet:pilot-1 700)
? 60 aurora: a sale, and nobody saw which goods left: 700
== the answer names goods that only a later reading shows
had 100 ore hold
60 spacemolt/sell {"item_id":"ore","quantity_sold":7,"total_earned":7}
  700 cr revenue:market_sale > wallet
120 read
  7 ore hold > nobody
= 60 sell goods(ore 7 hold:pilot-1) by(cash wallet:pilot-1 700)
== two of our pilots trade at a market, so nothing is sold
had 10 ore hold, 3000 cr bids:pilot-2
60 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  legs cr wallet 1900 revenue:market_sale -2000 expense:exchange_or_service_fee 100
  10 ore hold > expense:cogs_volume
90 pilot-2 observed
  hears exchange_fill {"side":"buy","orderId":"b1","itemId":"ore","quantity":10,"priceEach":2,"counterpartyPilotId":"pilot-1"}
  2000 cr bids > expense:market_purchase
  10 ore revenue:purchase_volume > locker
= 60 move goods(ore 10 hold:pilot-1) to(locker:aurora:pilot-2) seen(postgres:1, postgres:2, 90)
= 60 move cash(bids:pilot-2 2000) to(wallet:pilot-1) seen(postgres:1, postgres:2, 90)
= 60 spend by(cash wallet:pilot-1 100) into(fee) seen(postgres:1, postgres:2, 90)
== half of a trade inside the faction is a question, whoever names the other
had 10 ore hold, 9000 cr wallet
60 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
90 spacemolt/buy @borealis {"item_id":"ore","quantity_filled":2,"seller":"pilot-2"}
  400 cr wallet > expense:market_purchase
  2 ore revenue:purchase_volume > hold
120 spacemolt/sell @foundry {"item_id":"ore","quantity_sold":1,"fills":[{"quantity":1,"price_each":3,"source":"[LANTERN] Lantern Works"}]}
  300 cr revenue:market_sale > wallet
  1 ore hold > expense:cogs_volume
= 60 sell goods(ore 10 hold:pilot-1) by(cash wallet:pilot-1 2000)
= 90 @borealis buy by(cash wallet:pilot-1 400) goods(ore 2 hold:pilot-1)
= 120 @foundry sell goods(ore 1 hold:pilot-1) by(cash wallet:pilot-1 300)
? 60 aurora: a trade inside the faction, and only one half was seen: 2000
? 90 borealis: a trade inside the faction, and only one half was seen: 400
? 120 foundry: a trade inside the faction, and only one half was seen: 300
== a trade that names both of our pilots is joined before one that names nobody
had 10 ore hold, 9000 cr wallet:pilot-2, 2000 cr bids:pilot-2
30 pilot-2 spacemolt/buy {"item_id":"ore","quantity":10}
  3000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
60 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
90 pilot-2 observed
  hears exchange_fill {"side":"buy","orderId":"b1","itemId":"ore","quantity":10,"priceEach":2,"counterpartyPilotId":"pilot-1"}
  2000 cr bids > expense:market_purchase
  10 ore revenue:purchase_volume > locker
= 30 pilot-2 buy by(cash wallet:pilot-2 3000) goods(ore 10 hold:pilot-2)
= 60 move goods(ore 10 hold:pilot-1) to(locker:aurora:pilot-2) seen(postgres:2, postgres:3, 90)
= 60 move cash(bids:pilot-2 2000) to(wallet:pilot-1) seen(postgres:2, postgres:3, 90)
= 60 close bids:pilot-2 seen(postgres:2, postgres:3, 90)
== a trade in which the seller gets more than the buyer paid is no trade of ours
had 10 ore hold, 5000 cr wallet:pilot-2
60 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
90 pilot-2 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":1,"counterparty":"pilot-1"}]}
  1000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
= 60 sell goods(ore 10 hold:pilot-1) by(cash wallet:pilot-1 2000)
= 90 pilot-2 buy by(cash wallet:pilot-2 1000) goods(ore 10 hold:pilot-2)
? 60 aurora: a trade inside the faction, and only one half was seen: 3000
== the tax on goods from our own pilot is a fee
had 10 ore hold, 5000 cr wallet:pilot-2
60 pilot-2 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-1"}]}
  2100 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
65 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
look 62 pilot-1 {"credits":0,"fuel":0,"cargo":{"ore":10}}
= 60 pilot-2 move cash(wallet:pilot-2 2000) to(wallet:pilot-1) seen(postgres:1, postgres:2, 65)
= 60 pilot-2 move goods(ore 10 hold:pilot-1) to(hold:pilot-2) seen(postgres:1, postgres:2, 65)
= 60 pilot-2 spend by(cash wallet:pilot-2 100) into(fee:market) seen(postgres:1, postgres:2, 65)
= 62 @- #- count goods(fuel 0 tank:pilot-1)
== a pilot buys from an offer of the faction, which goes by its tag
had 5000 cr wallet, 1 cr wallet:pilot-2, 10 ore stock:faction_market_escrow:aurora
60 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"source":"[LANTERN] Lantern Works","counterparty":"clerk"}]}
  2000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
90 pilot-2 observed
  hears exchange_fill {"factionOrder":true,"side":"sell","orderId":"a1","itemId":"ore","quantity":10,"priceEach":2,"counterpartyPilotId":"pilot-1"}
  2000 cr revenue:market_sale > treasury
  10 ore stock:faction_market_escrow:aurora > expense:cogs_volume
= 60 move cash(wallet:pilot-1 2000) to(treasury) seen(postgres:1, postgres:2, 90)
= 60 move goods(ore 10 asks:aurora:faction) to(hold:pilot-1) seen(postgres:1, postgres:2, 90)
= 60 close asks:aurora:faction seen(postgres:1, postgres:2, 90)
== a pilot buys from his own offer
had 5000 cr wallet, 10 ore asks
60 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-1"}]}
  2100 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
61 observed
  hears exchange_fill {"side":"sell","orderId":"a1","itemId":"ore","quantity":10,"priceEach":2,"counterpartyPilotId":"pilot-1"}
  2000 cr revenue:market_sale > wallet
  10 ore asks > expense:cogs_volume
= 60 move goods(ore 10 asks:aurora:pilot-1) to(hold:pilot-1) seen(postgres:1, postgres:2, 61)
= 60 spend by(cash wallet:pilot-1 100) into(fee:market) seen(postgres:1, postgres:2, 61)
= 60 close asks:aurora:pilot-1 seen(postgres:1, postgres:2, 61)
== a purchase that names our pilot finds the sale that names nobody
had 10 ore hold:pilot-2, 5000 cr wallet
60 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
90 pilot-2 spacemolt/sell {"item_id":"ore","quantity_sold":10,"total_earned":20}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
= 60 move cash(wallet:pilot-1 2000) to(wallet:pilot-2) seen(postgres:1, postgres:2, 90)
= 60 move goods(ore 10 hold:pilot-2) to(hold:pilot-1) seen(postgres:1, postgres:2, 90)
== two halves more than an hour apart are two trades
until 3
had 10 ore hold:pilot-2, 5000 cr wallet
60 pilot-2 spacemolt/sell {"item_id":"ore","quantity_sold":10,"total_earned":20}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
3661 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
= 60 pilot-2 sell goods(ore 10 hold:pilot-2) by(cash wallet:pilot-2 2000)
= 3661 buy by(cash wallet:pilot-1 2000) goods(ore 10 hold:pilot-1)
? 3661 aurora: a trade inside the faction, and only one half was seen: 2000
== one purchase does not pay for two sales
had 20 ore hold:pilot-2, 5000 cr wallet
60 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
90 pilot-2 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-1"}]}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
120 pilot-2 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-1"}]}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
= 60 move cash(wallet:pilot-1 2000) to(wallet:pilot-2) seen(postgres:1, postgres:2, 90)
= 60 move goods(ore 10 hold:pilot-2) to(hold:pilot-1) seen(postgres:1, postgres:2, 90)
= 120 pilot-2 sell goods(ore 10 hold:pilot-2) by(cash wallet:pilot-2 2000)
? 120 aurora pilot-2: a trade inside the faction, and only one half was seen: 2000
== goods that only move are no half of a trade
had 10 ore hold:pilot-2, 5000 cr wallet
60 pilot-2 spacemolt_storage/deposit
  10 ore hold > shelf
90 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
= 60 pilot-2 move goods(ore 10 hold:pilot-2) to(aurora)
= 90 buy by(cash wallet:pilot-1 2000) goods(ore 10 hold:pilot-1)
? 90 aurora: a trade inside the faction, and only one half was seen: 2000
== one purchase from two of our pilots
had 4 ore hold:pilot-2, 6 ore hold:pilot-3, 5000 cr wallet
60 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":4,"price_each":2,"counterparty":"pilot-2"},{"quantity":6,"price_each":2,"counterparty":"pilot-3"}]}
  2000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
70 pilot-2 spacemolt/sell {"item_id":"ore","quantity_sold":4,"fills":[{"quantity":4,"price_each":2,"counterparty":"pilot-1"}]}
  800 cr revenue:market_sale > wallet
  4 ore hold > expense:cogs_volume
80 pilot-3 spacemolt/sell {"item_id":"ore","quantity_sold":6,"fills":[{"quantity":6,"price_each":2,"counterparty":"pilot-1"}]}
  1200 cr revenue:market_sale > wallet
  6 ore hold > expense:cogs_volume
= 60 move cash(wallet:pilot-1 800) to(wallet:pilot-2) seen(postgres:1, postgres:2, postgres:3, 80)
= 60 move goods(ore 4 hold:pilot-2, ore 6 hold:pilot-3) to(hold:pilot-1) seen(postgres:1, postgres:2, postgres:3, 80)
= 60 move cash(wallet:pilot-1 1200) to(wallet:pilot-3) seen(postgres:1, postgres:2, postgres:3, 80)
== a sale of more goods than were bought is another sale
had 5 ore hold:pilot-2, 2 water hold:pilot-2, 5000 cr wallet
60 spacemolt/buy {"item_id":"ore","quantity":5,"fills":[{"quantity":5,"price_each":4,"counterparty":"pilot-2"}]}
  2000 cr wallet > expense:market_purchase
  5 ore revenue:purchase_volume > hold
90 pilot-2 spacemolt/sell
  2000 cr revenue:market_sale > wallet
  5 ore hold > expense:cogs_volume
  2 water hold > expense:cogs_volume
= 60 buy by(cash wallet:pilot-1 2000) goods(ore 5 hold:pilot-1)
= 90 pilot-2 sell goods(ore 5 hold:pilot-2 5, water 2 hold:pilot-2 2) basis(estimated) note(one price for several goods, shared by what each would bring) by(cash wallet:pilot-2 2000)
? 60 aurora: a trade inside the faction, and only one half was seen: 2000
== halves that name another partner belong to other trades
had 5000 cr wallet, 10 ore hold:pilot-2, 4 water hold:pilot-3
60 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-3"}]}
  2000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
70 pilot-2 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-1"}]}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
80 spacemolt/buy {"item_id":"water","quantity":4,"fills":[{"quantity":4,"price_each":2,"counterparty":"pilot-3"}]}
  800 cr wallet > expense:market_purchase
  4 water revenue:purchase_volume > hold
90 pilot-3 spacemolt/sell {"item_id":"water","quantity_sold":4,"fills":[{"quantity":4,"price_each":2,"counterparty":"pilot-2"}]}
  800 cr revenue:market_sale > wallet
  4 water hold > expense:cogs_volume
= 60 buy by(cash wallet:pilot-1 2000) goods(ore 10 hold:pilot-1)
= 70 pilot-2 sell goods(ore 10 hold:pilot-2) by(cash wallet:pilot-2 2000)
= 80 buy by(cash wallet:pilot-1 800) goods(water 4 hold:pilot-1)
= 90 pilot-3 sell goods(water 4 hold:pilot-3) by(cash wallet:pilot-3 800)
? 60 aurora: a trade inside the faction, and only one half was seen: 5600
== a trade out of two places into two places
had 4 ore hold, 6 ore locker, 5000 cr wallet:pilot-2
60 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr revenue:market_sale > wallet
  4 ore hold > expense:cogs_volume
  6 ore locker > expense:cogs_volume
90 pilot-2 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-1"}]}
  2000 cr wallet > expense:market_purchase
  7 ore revenue:purchase_volume > hold
  3 ore revenue:purchase_volume > locker
= 60 move goods(ore 4 hold:pilot-1, ore 3 locker:aurora:pilot-1) to(hold:pilot-2) seen(postgres:1, postgres:2, 90)
= 60 move goods(ore 3 locker:aurora:pilot-1) to(locker:aurora:pilot-2) seen(postgres:1, postgres:2, 90)
= 60 move cash(wallet:pilot-2 2000) to(wallet:pilot-1) seen(postgres:1, postgres:2, 90)
== credits that one of our pilots sent, and nobody says who, are found
had 1 fuel tank
apart gift cr 700
60 read
  700 cr asset:transfer_control_in:fleet > wallet
= 60 gap how(found) cash(wallet:pilot-1 700)
== a stranger's offer names the partner of a trade from hand to hand
had 5000 cr wallet
60 observed
  hears trade_offer_received {"tradeId":"t1","offererId":"vega"}
120 spacemolt_transfer/trade_accept {"trade_id":"t1"}
  900 cr wallet > expense:player_trade
  3 ore revenue:player_trade_volume > hold
= 120 buy <vega> by(cash wallet:pilot-1 900) goods(ore 3 hold:pilot-1)
== our offer is taken, and the reading beside it shows both halves
had 1000 cr wallet
60 spacemolt_transfer/trade_offer {"trade_id":"t1"}
  args {"target":"vega","offer_credits":9,"request_items":[{"item_id":"ore","quantity":3}]}
600 observed
  hears trade_complete {"tradeId":"t1"}
  900 cr wallet > nobody
  3 ore nobody > hold
= 600 buy <vega> by(cash wallet:pilot-1 900) goods(ore 3 hold:pilot-1)
== goods for goods, from hand to hand
had 5 ore hold
60 spacemolt_transfer/trade_offer {"trade_id":"t1"}
  args {"target":"vega","offer_items":[{"item_id":"ore","quantity":5}],"request_items":[{"item_id":"water","quantity":2}],"offer_credits":0,"request_credits":0}
120 observed
  hears trade_complete {"tradeId":"t1"}
  5 ore hold > nobody
  2 water nobody > hold
= 120 buy <vega> give(ore 5 hold:pilot-1) goods(water 2 hold:pilot-1)
== goods and credits that we give away by hand
had 5 ore hold, 1000 cr wallet
60 spacemolt_transfer/trade_offer {"trade_id":"t1"}
  args {"target":"vega","offer_items":[{"item_id":"ore","quantity":5}],"request_items":[],"offer_credits":4,"request_credits":0}
120 observed
  hears trade_complete {"tradeId":"t1"}
  5 ore hold > nobody
  400 cr wallet > nobody
= 120 use <vega> goods(ore 5 hold:pilot-1) into(aid)
= 120 spend <vega> by(cash wallet:pilot-1 400) into(aid)
== goods and credits that a stranger gives by hand
had 1000 cr wallet
60 spacemolt_transfer/trade_offer {"trade_id":"t1"}
  args {"target":"vega","offer_items":[],"request_items":[{"item_id":"water","quantity":2}],"offer_credits":0,"request_credits":4}
120 observed
  hears trade_complete {"tradeId":"t1"}
  2 water nobody > hold
  400 cr nobody > wallet
= 120 collect <vega> from(support) to(cash wallet:pilot-1 400)
= 120 gain <vega> how(given) goods(water 2 hold:pilot-1)
== the message says how much was paid in the end
had 5 ore hold
60 spacemolt_transfer/trade_offer {"trade_id":"t1"}
  args {"target":"vega","offer_items":[{"item_id":"ore","quantity":5}],"request_items":[],"offer_credits":0,"request_credits":9}
120 observed
  hears trade_complete {"tradeId":"t1","paidCredits":8}
  5 ore hold > nobody
  800 cr nobody > wallet
= 120 sell <vega> goods(ore 5 hold:pilot-1) by(cash wallet:pilot-1 800)
== goods that leave a shelf in the moment in which they arrive are not missing
had 5 ore hold, 1 cr wallet:pilot-2
60 pilot-2 spacemolt_storage/withdraw
  5 ore shelf > hold
60 spacemolt_storage/deposit
  5 ore hold > shelf
= 60 pilot-2 move goods(ore 5 aurora) to(hold:pilot-2)
= 60 move goods(ore 5 hold:pilot-1) to(aurora)
== a trade between two of our pilots, from hand to hand, only moves
had 5 ore hold, 1000 cr wallet:pilot-2
60 spacemolt_transfer/trade_offer {"trade_id":"t1"}
  args {"target":"pilot-2","offer_items":[{"item_id":"ore","quantity":5}],"request_items":[],"offer_credits":0,"request_credits":4}
120 pilot-2 spacemolt_transfer/trade_accept {"trade_id":"t1","partner_id":"pilot-1"}
  5 ore stock:fleet_trade_transit:aurora > hold
  400 cr wallet > asset:transfer_control_out:fleet
121 observed
  hears trade_complete {"tradeId":"t1"}
  5 ore hold > nobody
  400 cr nobody > wallet
apart gift cr -400
apart gift ore 5
= 120 pilot-2 move cash(wallet:pilot-2 400) to(wallet:pilot-1) seen(postgres:2, postgres:3, 121)
= 120 pilot-2 move goods(ore 5 hold:pilot-1) to(hold:pilot-2) seen(postgres:2, postgres:3, 121)
== two bids wait with their tax, which goes into the goods of the one and comes back with the other
had 100000 cr wallet
60 spacemolt_market/create_buy_order {"item_id":"water","order_id":"b1","quantity":1000,"price_each":0.09,"listing_fee":1,"quantity_filled":0,"quantity_listed":1000,"remaining_escrowed":94.5}
  9550 cr wallet > expense:market_purchase
  9000 cr expense:market_purchase > bids
90 spacemolt_market/create_buy_order {"item_id":"ore","order_id":"b2","quantity":10,"price_each":6,"quantity_filled":0,"remaining_escrowed":63}
  6300 cr wallet > expense:market_purchase
  6000 cr expense:market_purchase > bids
120 observed @borealis
  hears exchange_fill {"side":"buy","baseId":"aurora","itemId":"water","orderId":"b1","quantity":500,"priceEach":0.09,"counterpartyPilotId":"vega"}
  4500 cr bids > expense:market_purchase
  700 cr revenue:mission_or_bounty > wallet
180 spacemolt_market/cancel_order {"order_id":"b2","returned_credits":63}
  hears exchange_fill {"side":"buy","baseId":"aurora","itemId":"water","orderId":"b1","quantity":500,"priceEach":0.09,"counterpartyPilotId":"vega"}
  6300 cr revenue:market_sale > wallet
  10500 cr bids > revenue:market_sale
  1000 water revenue:purchase_volume > locker
= 60 begin bids:pilot-1 as(bid) cash(wallet:pilot-1 9450)
= 60 spend by(cash wallet:pilot-1 100) into(fee:listing)
= 90 move cash(wallet:pilot-1 6300) to(bids:pilot-1)
= 120 buy <vega> by(escrow bids:pilot-1 4725) goods(water 500 locker:aurora:pilot-1)
= 120 @borealis earn services(mission) by(cash wallet:pilot-1 700)
= 180 buy <vega> by(escrow bids:pilot-1 4725) goods(water 500 locker:aurora:pilot-1)
= 180 move cash(bids:pilot-1 6300) to(wallet:pilot-1)
= 180 close bids:pilot-1
== a reading shows two bids at once, later that one came back, and the other vanishes with all that was paid above its price
had 100000 cr wallet
60 spacemolt_market/create_buy_order {"item_id":"water","order_id":"b1","quantity":10,"price_each":9,"quantity_filled":0,"remaining_escrowed":94.5}
  9450 cr wallet > expense:market_purchase
90 spacemolt_market/create_buy_order {"item_id":"ore","order_id":"b2","quantity":10,"price_each":6,"quantity_filled":0}
  6300 cr wallet > expense:market_purchase
  15000 cr expense:market_purchase > bids
120 spacemolt_market/cancel_order {"order_id":"b1","returned_credits":94.5}
  hears exchange_fill {"side":"buy","itemId":"ore","orderId":"b2","quantity":5,"priceEach":6,"counterpartyPilotId":"vega"}
  9450 cr revenue:market_sale > wallet
  5 ore revenue:purchase_volume > locker
140 read
  12000 cr bids > nobody
240 read
  3500 cr bids > nobody
apart bids:pilot-1 cr 500
apart wallet:pilot-1 cr -500
= 60 begin bids:pilot-1 as(bid) cash(wallet:pilot-1 9450)
= 90 move cash(wallet:pilot-1 6300) to(bids:pilot-1)
= 120 buy <vega> by(escrow bids:pilot-1 3150) goods(ore 5 locker:aurora:pilot-1)
= 120 move cash(bids:pilot-1 9450) to(wallet:pilot-1)
= 240 move cash(bids:pilot-1 3150) to(wallet:pilot-1)
= 240 gap how(missing) cash(wallet:pilot-1 3650)
= 240 close bids:pilot-1
== an offer waits, is taken in part while another is placed, and the rest comes back
had 13 water hold, 1000 cr wallet
60 spacemolt_market/create_sell_order {"item_id":"water","order_id":"a1","quantity":10,"price_each":15,"listing_fee":1,"quantity_filled":0,"quantity_listed":10}
  100 cr wallet > expense:exchange_or_service_fee
  10 water hold > expense:cogs_volume
  10 water expense:cogs_volume > asks
120 spacemolt_market/create_sell_order {"item_id":"water","order_id":"a2","quantity":3,"price_each":16}
  hears exchange_fill {"side":"sell","baseId":"aurora","itemId":"water","orderId":"a1","quantity":4,"priceEach":15,"counterpartyPilotId":"kestrel"}
  6000 cr revenue:market_sale > wallet
  3 water hold > expense:cogs_volume
  1 water asks > expense:cogs_volume
180 spacemolt_market/cancel_order {"order_id":"a1","item_id":"water","quantity_filled":4,"total_earned":60}
  6 water expense:cogs_volume > hold
  6 water asks > expense:cogs_volume
= 60 begin asks:aurora:pilot-1 as(ask) goods(water 10 hold:pilot-1)
= 60 spend by(cash wallet:pilot-1 100) into(fee)
= 120 sell <kestrel> goods(water 4 asks:aurora:pilot-1) by(cash wallet:pilot-1 6000)
= 120 move goods(water 3 hold:pilot-1) to(asks:aurora:pilot-1)
= 180 move goods(water 6 asks:aurora:pilot-1) to(hold:pilot-1)
== a bid is filled in part at once, and the rest waits with its tax
had 10000 cr wallet
60 spacemolt_market/create_buy_order {"item_id":"water","order_id":"b1","quantity":5,"price_each":9,"quantity_filled":3,"remaining":2,"remaining_escrowed":18.1,"fills":[{"quantity":3,"price_each":8,"counterparty":"vega"}]}
  4225 cr wallet > expense:market_purchase
  3 water revenue:purchase_volume > locker
= 60 buy <vega> by(cash wallet:pilot-1 2415) goods(water 3 locker:aurora:pilot-1)
= 60 begin bids:pilot-1 as(bid) cash(wallet:pilot-1 1810)
apart bids:pilot-1 cr 10
== one answer names two offers of one kind, another kind and a refused one, and one kind comes back
had 10 water hold, 4 ore hold, 1 water locker
60 spacemolt_market/create_sell_order {"results":[{"item_id":"water","order_id":"a1","quantity":4},{"item_id":"water","order_id":"a2","quantity":6,"quantity_filled":1},{"item_id":"ore","order_id":"a3","quantity":4},{"success":false,"item_id":"water","quantity":9,"order_id":"a4"}]}
  900 cr revenue:market_sale > wallet
  10 water hold > expense:cogs_volume
  4 ore hold > expense:cogs_volume
  4 ore expense:cogs_volume > asks
120 spacemolt_market/cancel_order {"order_id":"a1"}
  9 water expense:cogs_volume > hold
  4 ore asks > expense:cogs_volume
  1 water locker > nobody
= 60 sell goods(water 1 hold:pilot-1) by(cash wallet:pilot-1 900)
= 60 begin asks:aurora:pilot-1 as(ask) goods(ore 4 hold:pilot-1, water 9 hold:pilot-1)
= 120 move goods(water 9 asks:aurora:pilot-1) to(hold:pilot-1)
= 120 move goods(ore 4 asks:aurora:pilot-1) to(locker:aurora:pilot-1)
= 120 gap how(missing) goods(ore 4 locker:aurora:pilot-1, water 1 locker:aurora:pilot-1)
= 120 close asks:aurora:pilot-1
== an offer changes: goods come back, more go in for a fee, all vanish, and some are found
had 10 water hold, 1000 cr wallet, 3 water stock:faction_market_escrow:aurora
60 spacemolt_market/create_sell_order {"item_id":"water","order_id":"a1","quantity":5,"price_each":15}
  5 water hold > expense:cogs_volume
  5 water expense:cogs_volume > asks
120 spacemolt_market/modify_order {"order_id":"a1"}
  4 water revenue:purchase_volume > hold
  3 water asks > expense:cogs_volume
180 spacemolt_market/modify_order {"order_id":"a1","listing_fee":1}
  100 cr wallet > expense:market_purchase
  2 water hold > expense:cogs_volume
  2 water revenue:purchase_volume > asks
240 spacemolt_market/modify_order {"order_id":"a1"}
  4 water asks > expense:cogs_volume
300 spacemolt_market/modify_order {"order_id":"a1"}
  3 water revenue:purchase_volume > asks
= 60 begin asks:aurora:pilot-1 as(ask) goods(water 5 hold:pilot-1)
= 120 move goods(water 4 asks:aurora:pilot-1) to(hold:pilot-1)
= 180 move goods(water 2 hold:pilot-1) to(asks:aurora:pilot-1)
= 180 spend by(cash wallet:pilot-1 100) into(fee:listing)
= 240 move goods(water 3 asks:aurora:pilot-1) to(locker:aurora:pilot-1)
= 240 gap how(missing) goods(water 3 locker:aurora:pilot-1)
= 240 close asks:aurora:pilot-1
= 300 begin asks:aurora:pilot-1 as(ask)
= 300 gap how(found) goods(water 3 asks:aurora:pilot-1)
== one of our pilots bids, and takes at once what another offers
had 10 ore hold:pilot-2, 9000 cr wallet
60 pilot-2 spacemolt_market/create_sell_order {"item_id":"ore","order_id":"a1","quantity":10,"price_each":5}
  10 ore hold:pilot-2 > expense:cogs_volume
  10 ore expense:cogs_volume > asks:pilot-2
120 spacemolt_market/create_buy_order {"item_id":"ore","quantity":4,"price_each":5,"fills":[{"quantity":4,"price_each":5,"counterparty":"pilot-2"}]}
  2000 cr wallet > expense:market_purchase
  4 ore revenue:purchase_volume > hold
126 pilot-2 observed
  hears exchange_fill {"side":"sell","orderId":"a1","itemId":"ore","quantity":4,"priceEach":5,"counterpartyPilotId":"pilot-1"}
  2000 cr revenue:market_sale > wallet:pilot-2
  4 ore asks:pilot-2 > expense:cogs_volume
= 60 pilot-2 begin asks:aurora:pilot-2 as(ask) goods(ore 10 hold:pilot-2)
= 120 move cash(wallet:pilot-1 2000) to(wallet:pilot-2) seen(postgres:2, postgres:3, 126)
= 120 move goods(ore 4 asks:aurora:pilot-2) to(hold:pilot-1) seen(postgres:2, postgres:3, 126)
== a fill that a reading shows a moment later
had 10 ore hold
60 spacemolt/create_sell_order {"order_id":"o1","item_id":"ore","quantity":10,"price_each":5}
  10 ore hold > asks
120 observed
  hears exchange_fill {"side":"sell","orderId":"o1","itemId":"ore","quantity":4,"priceEach":5,"counterpartyPilotId":"vega"}
126 read
  2000 cr nobody > wallet
= 60 begin asks:aurora:pilot-1 as(ask) goods(ore 10 hold:pilot-1)
= 120 sell <vega> goods(ore 4 asks:aurora:pilot-1) by(cash wallet:pilot-1 2000) seen(postgres:2, postgres:3, 126)
== a sale from an offer whose credits no reading shows
had 10 ore hold
60 spacemolt/create_sell_order {"order_id":"o1","item_id":"ore","quantity":10,"price_each":5}
  10 ore hold > asks
120 observed
  hears exchange_fill {"side":"sell","orderId":"o1","itemId":"ore","quantity":4,"priceEach":5,"counterpartyPilotId":"vega"}
  4 ore asks > expense:cogs_volume
= 60 begin asks:aurora:pilot-1 as(ask) goods(ore 10 hold:pilot-1)
= 120 move goods(ore 4 asks:aurora:pilot-1) to(locker:aurora:pilot-1)
= 120 gap how(missing) goods(ore 4 locker:aurora:pilot-1)
? 120 wallet:pilot-1: a message names a sum that no reading shows: 2000
== a fill beside goods that were found
had 9000 cr wallet, 3 ore locker
60 spacemolt/create_buy_order {"order_id":"o1","item_id":"ore","quantity":10,"price_each":5}
  5000 cr wallet > bids
120 observed
  hears exchange_fill {"side":"buy","orderId":"o1","itemId":"ore","quantity":4,"priceEach":5,"counterpartyPilotId":"vega"}
  2000 cr bids > expense:market_purchase
  1 water nobody > locker
  3 ore locker > nobody
  4 ore revenue:purchase_volume > hold
= 60 begin bids:pilot-1 as(bid) cash(wallet:pilot-1 5000)
= 120 buy <vega> by(escrow bids:pilot-1 2000) goods(ore 4 hold:pilot-1)
= 120 gap how(found) goods(water 1 locker:aurora:pilot-1)
= 120 gap how(missing) goods(ore 3 locker:aurora:pilot-1)
== a job waits in the plant while another station falls, then delivers what it made
had 100000 cr treasury, 100 ore shelf
60 spacemolt_facility/job_add {"job_id":"j1","runs":2,"recipe_id":"make-steel","escrowed":{"labor":12,"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  1200 cr treasury > expense:facility_labor:aurora
  8 ore shelf > stock:craft_wip:aurora
300 observed
  hears base_destroyed {"baseId":"borealis"}
600 observed
  hears crafting_update {"jobs":[{"jobId":"j1","storage":"faction","completed":true,"outputs":[{"itemId":"steel","quantity":4}]}]}
  in postgres:N#job:0:j1
  8 ore stock:craft_wip:aurora > expense:craft_input
  4 steel revenue:crafting_output > shelf
= 60 begin job:j1 as(job) goods(ore 8 aurora) cash(treasury 1200) makes(steel 4) recipe(make-steel)
= 600 spend by(escrow job:j1 1200) into(job:j1 fee)
= 600 yield job:j1 used(ore 8 job:j1) goods(steel 4 aurora) final(yes)
== a job delivers in two parts, and the first says how many are still to come
had 100000 cr treasury, 100 ore shelf
60 spacemolt_facility/job_add {"job_id":"j1","runs":2,"recipe_id":"make-steel","escrowed":{"labor":12,"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2},{"item_id":"slag","quantity":1}]}
  1200 cr treasury > expense:facility_labor:aurora
  8 ore shelf > stock:craft_wip:aurora
600 observed
  hears crafting_update {"jobs":[{"jobId":"j1","storage":"faction","completed":false,"outputs":[{"itemId":"steel","quantity":1},{"itemId":"slag","quantity":2}]}]}
  in postgres:N#job:0:j1
  1 steel revenue:crafting_output > shelf
  2 slag revenue:crafting_output > shelf
900 observed
  hears crafting_update {"jobs":[{"jobId":"j1","storage":"faction","completed":true,"outputs":[{"itemId":"steel","quantity":3}]}]}
  in postgres:N#job:0:j1
  8 ore stock:craft_wip:aurora > expense:craft_input
  3 steel revenue:crafting_output > shelf
= 60 begin job:j1 as(job) goods(ore 8 aurora) cash(treasury 1200) makes(slag 2, steel 4) recipe(make-steel)
= 600 spend by(escrow job:j1 1200) into(job:j1 fee)
= 600 yield job:j1 used(ore 8 job:j1) goods(slag 2 aurora 2, steel 1 aurora 1) basis(estimated) note(one price for several goods, shared by what each would bring) left(3)
= 900 yield job:j1 goods(steel 3 aurora) final(yes)
== a cancelled job gives back what it held, and the reading that shows it later is no second refund
had 100000 cr treasury, 100 ore shelf
60 spacemolt_facility/job_add {"job_id":"j1","runs":2,"recipe_id":"make-steel","escrowed":{"labor":12,"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  1200 cr treasury > expense:facility_labor:aurora
  8 ore shelf > stock:craft_wip:aurora
120 spacemolt_facility/job_cancel {"job_id":"j1","refunded":{"labor":12,"inputs":[{"item_id":"ore","quantity":8}]}}
180 nobody spacemolt_faction/info
  1200 cr nobody > treasury
  in postgres:N#job:0:j1
  8 ore stock:craft_wip:aurora > shelf
= 60 begin job:j1 as(job) goods(ore 8 aurora) cash(treasury 1200) makes(steel 4) recipe(make-steel)
= 120 move cash(job:j1 1200) to(treasury)
= 120 move goods(ore 8 job:j1) to(aurora)
= 120 close job:j1
== a job that ends without goods was wasted
had 100000 cr treasury, 100 ore shelf
60 spacemolt_facility/job_add {"job_id":"j1","runs":2,"recipe_id":"make-steel","escrowed":{"labor":12,"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  1200 cr treasury > expense:facility_labor:aurora
  8 ore shelf > stock:craft_wip:aurora
600 observed
  hears crafting_update {"jobs":[{"jobId":"j1","storage":"faction","completed":true,"outputs":[]}]}
  in postgres:N#job:0:j1
  8 ore stock:craft_wip:aurora > expense:craft_input
= 60 begin job:j1 as(job) goods(ore 8 aurora) cash(treasury 1200) makes(steel 4) recipe(make-steel)
= 600 spend by(escrow job:j1 1200) into(waste)
= 600 use goods(ore 8 job:j1) into(waste)
= 600 close job:j1
== a job that nobody saw begin delivers old goods
60 observed
  hears crafting_update {"jobs":[{"jobId":"j9","storage":"faction","completed":true,"outputs":[{"itemId":"steel","quantity":4}]}]}
  4 steel revenue:crafting_output > shelf
= 60 open goods(steel 4 aurora ?) basis(estimated)
? 60 aurora: a job delivered, and nobody saw it begin: 4 steel
== a ship is built from materials, and another from credits
had 100000 cr wallet, 5 steel hold
60 spacemolt_ship/commission_ship {"commission_id":"c1","materials_supplied":[{"item_id":"steel","quantity":5}]}
70 read
  5 steel hold > nobody
80 spacemolt_ship/commission_ship {"commission_id":"c2"}
  15000 cr wallet > asset:ship_commission
600 observed
  hears ship_commission_complete {"commissionId":"c1","shipId":"s8","shipClass":"scout","baseId":"aurora"}
  hears ship_commission_complete {"commissionId":"c2","shipId":"s9","shipClass":"hauler","baseId":"aurora"}
660 spacemolt_ship/sell_ship_to_order {"ship_id":"s9"}
  20000 cr revenue:market_sale > wallet
= 60 begin commission:c1 as(build) goods(steel 5 hold:pilot-1) seen(postgres:1, postgres:2, 70)
= 80 begin commission:c2 as(build) cash(wallet:pilot-1 15000)
= 600 yield commission:c1 plant(ship:s8 scout) final(yes) used(steel 5 commission:c1)
= 600 spend by(escrow commission:c2 15000) into(commission:c2)
= 600 yield commission:c2 plant(ship:s9 hauler) final(yes)
= 660 sell plant(ship:s9) by(cash wallet:pilot-1 20000)
apart commission cr -15000
== a cancelled commission gives back a part, and the rest was wasted
had 100000 cr wallet, 5 steel hold
60 spacemolt_ship/commission_ship {"commission_id":"c1","materials_supplied":[{"item_id":"steel","quantity":5}]}
  15000 cr wallet > asset:ship_commission
  5 steel hold > nobody
600 spacemolt_ship/cancel_commission {"commission_id":"c1","refund":120,"materials_returned":[{"item_id":"steel","quantity":4}]}
  12000 cr asset:ship_commission > wallet
  4 steel stock:commission_materials > locker
  1 steel nobody > hold
apart commission cr -3000
apart commission steel 4
= 60 begin commission:c1 as(build) goods(steel 5 hold:pilot-1) cash(wallet:pilot-1 15000)
= 600 spend by(escrow commission:c1 3000) into(waste)
= 600 use goods(steel 1 commission:c1) into(waste)
= 600 move cash(commission:c1 12000) to(wallet:pilot-1)
= 600 move goods(steel 4 commission:c1) to(locker:aurora:pilot-1)
= 600 gap how(found) goods(steel 1 hold:pilot-1)
= 600 close commission:c1
== two jobs of one answer share by their bills what went into the plant, and a message ends the one it names
had 30 ore hold
60 spacemolt/craft {"results":[{"job_id":"j1","runs":1,"escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]},{"job_id":"j2","runs":2,"escrowed":{"inputs":[{"item_id":"ore","quantity":4}]},"produces":[{"item_id":"plate","quantity":1}]}]}
  13 ore hold > expense:craft_input
600 observed
  hears crafting_update {"jobs":[{"jobId":"j1","storage":"cargo","completed":true,"outputs":[{"itemId":"steel","quantity":2}]}]}
  1 plate revenue:crafting_output > hold
  2 steel revenue:crafting_output > hold
= 60 begin job:j1 as(job) goods(ore 8 hold:pilot-1) makes(steel 2)
= 60 begin job:j2 as(job) goods(ore 5 hold:pilot-1) makes(plate 2)
= 600 yield job:j1 used(ore 8 job:j1) goods(steel 2 hold:pilot-1) final(yes)
= 600 yield job:j2 used(ore 5 job:j2) goods(plate 1 hold:pilot-1) left(1)
== parts from the own locker, which nobody counts at once
had 20 ore locker, 900 cr wallet
60 spacemolt_facility/job_add {"job_id":"j1","escrowed":{"labor":5,"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  args {"source":"storage"}
  500 cr wallet > expense:facility_labor:aurora
600 read
  in station-storage:aurora:postgres:N
  8 ore locker > expense:lockbox_shrinkage_volume:aurora
apart job cr 500
apart job ore 8
= 60 begin job:j1 as(job) goods(ore 8 locker:aurora:pilot-1) cash(wallet:pilot-1 500) makes(steel 2)
== parts and a fee of the faction that ecdysis does not post at once
had 1 fuel tank, 20 ore shelf, 1000 cr treasury
60 spacemolt/craft {"job_id":"j1","escrowed":{"labor":5,"fee":1,"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  args {"source":"faction","deliver_to":"faction"}
apart job cr 600
apart job ore 8
= 60 begin job:j1 as(job) goods(ore 8 aurora) cash(treasury 600) makes(steel 2)
== a question about a job changes nothing, and a message without a list delivers into the own locker
had 8 ore hold
60 spacemolt/craft {"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  8 ore hold > expense:craft_input
90 spacemolt_facility/job_status {"job_id":"j1"}
600 observed
  hears crafting_update {"jobId":"j1","storage":"storage","completed":true,"outputs":[{"itemId":"steel","quantity":2}]}
= 60 begin job:j1 as(job) goods(ore 8 hold:pilot-1) makes(steel 2)
= 600 yield job:j1 used(ore 8 job:j1) goods(steel 2 locker:aurora:pilot-1) final(yes)
== a message delivers into the hold, and the reading that shows it later is no second delivery
had 8 ore hold
60 spacemolt/craft {"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  8 ore hold > expense:craft_input
600 observed
  hears crafting_update {"jobId":"j1","storage":"cargo","completed":true,"outputs":[{"itemId":"steel","quantity":2}]}
660 read
  2 steel nobody > hold
= 60 begin job:j1 as(job) goods(ore 8 hold:pilot-1) makes(steel 2)
= 600 yield job:j1 used(ore 8 job:j1) goods(steel 2 hold:pilot-1) final(yes)
== a job that is over with less than it promised keeps nothing back
had 8 ore hold
60 spacemolt/craft {"job_id":"j1","runs":2,"escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  8 ore hold > expense:craft_input
600 observed
  hears crafting_update {"jobId":"j1","storage":"storage","completed":true,"outputs":[{"itemId":"steel","quantity":3}]}
= 60 begin job:j1 as(job) goods(ore 8 hold:pilot-1) makes(steel 4)
= 600 yield job:j1 used(ore 8 job:j1) goods(steel 3 locker:aurora:pilot-1) final(yes)
== goods that ecdysis counts twice, at a message without a name and at the list of jobs, are made once
had 20 ore shelf
60 spacemolt/craft {"job_id":"j1","runs":4,"escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  args {"source":"faction","deliver_to":"faction"}
  8 ore shelf > stock:craft_wip:aurora
600 observed
  hears crafting_update {"storage":"faction","outputs":[{"itemId":"steel","quantity":2}]}
  2 steel revenue:crafting_output > shelf
630 observed
  hears crafting_update {"storage":"storage","outputs":[{"itemId":"steel","quantity":2}]}
  hears crafting_update {"jobId":"j1","storage":"faction","completed":false,"outputs":[{"itemId":"steel","quantity":2}]}
  in postgres:N#job:0:j1
  2 steel revenue:crafting_output > shelf
650 spacemolt_facility/job_list {"jobs":[],"total_jobs":0}
  in postgres:N#job:0:j1
  8 ore stock:craft_wip:aurora > expense:craft_input
  3 steel revenue:crafting_output > shelf
680 observed
  hears crafting_update {"storage":"faction","outputs":[{"itemId":"steel","quantity":1}]}
  1 steel revenue:crafting_output > shelf
700 spacemolt_facility/job_list {"jobs":[],"total_jobs":0}
  in postgres:N#job:0:j1
  1 steel revenue:crafting_output > shelf
= 60 begin job:j1 as(job) goods(ore 8 aurora) makes(steel 8)
= 600 yield job:j1 used(ore 8 job:j1) goods(steel 2 aurora) left(6)
= 630 yield job:j1 goods(steel 2 aurora, steel 2 locker:aurora:pilot-1) left(2)
= 650 yield job:j1 goods(steel 1 aurora) left(1)
= 680 yield job:j1 goods(steel 1 aurora) final(yes)
== goods without the name of a job come from the pilot's own, the oldest first
had 30 ore shelf
60 pilot-2 spacemolt/craft {"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"plate","quantity":2}]}
  8 ore shelf > stock:craft_wip:aurora
90 pilot-3 spacemolt/craft @borealis {"job_id":"j2","escrowed":{"inputs":[{"item_id":"ore","quantity":6}]},"produces":[{"item_id":"steel","quantity":2}]}
  6 ore shelf:aurora > stock:craft_wip:aurora
120 spacemolt/craft @borealis {"job_id":"j3","escrowed":{"inputs":[{"item_id":"ore","quantity":7}]},"produces":[{"item_id":"steel","quantity":2}]}
  7 ore shelf:aurora > stock:craft_wip:aurora
150 spacemolt/craft @borealis {"job_id":"j4","escrowed":{"inputs":[{"item_id":"ore","quantity":5}]},"produces":[{"item_id":"steel","quantity":2}]}
  5 ore shelf:aurora > stock:craft_wip:aurora
600 observed
  hears crafting_update {"storage":"faction","outputs":[{"itemId":"plate","quantity":3},{"itemId":"steel","quantity":5}]}
  3 plate revenue:crafting_output > shelf
  5 steel revenue:crafting_output > shelf
700 observed
  in postgres:N#job:0:j4
  5 ore stock:craft_wip:aurora > expense:craft_input
apart job ore -15
= 60 pilot-2 begin job:j1 as(job) goods(ore 8 aurora) makes(plate 2)
= 90 @borealis pilot-3 begin job:j2 as(job) goods(ore 6 aurora) makes(steel 2)
= 120 @borealis begin job:j3 as(job) goods(ore 7 aurora) makes(steel 2)
= 150 @borealis begin job:j4 as(job) goods(ore 5 aurora) makes(steel 2)
= 600 @borealis yield job:j3 used(ore 7 job:j3) goods(steel 2 aurora) final(yes)
= 600 @borealis yield job:j4 used(ore 5 job:j4) goods(steel 2 aurora) final(yes)
= 600 yield job:j1 used(ore 8 job:j1) goods(plate 2 aurora) final(yes)
= 600 open goods(plate 1 aurora ?, steel 1 aurora ?) basis(estimated)
? 600 aurora: a job delivered, and nobody saw it begin: 1 plate
? 600 aurora: a job delivered, and nobody saw it begin: 1 steel
== a message names the second of two jobs, of another pilot at another station
had 30 ore shelf
60 spacemolt/craft {"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  8 ore shelf > stock:craft_wip:aurora
90 pilot-3 spacemolt/craft #dig {"job_id":"j2","escrowed":{"inputs":[{"item_id":"ore","quantity":6}]},"produces":[{"item_id":"steel","quantity":2}]}
  6 ore shelf > stock:craft_wip:aurora
600 observed @borealis
  hears crafting_update {"jobId":"j2","storage":"faction","completed":true,"outputs":[{"itemId":"steel","quantity":2}]}
  in postgres:N#job:0:j2
  6 ore stock:craft_wip:aurora > expense:craft_input
  2 steel revenue:crafting_output > shelf:aurora
  1 water nobody > hold
= 60 begin job:j1 as(job) goods(ore 8 aurora) makes(steel 2)
= 90 #dig pilot-3 begin job:j2 as(job) goods(ore 6 aurora) makes(steel 2)
= 600 #dig yield job:j2 used(ore 6 job:j2) goods(steel 2 aurora) final(yes)
= 600 @borealis gap how(found) goods(water 1 hold:pilot-1)
== a thing made at once ends no job for the same thing, only the one that a message names
had 30 ore hold
60 spacemolt/craft {"results":[{"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]},{"job_id":"j2","escrowed":{"inputs":[{"item_id":"ore","quantity":4}]},"produces":[{"item_id":"plate","quantity":1}]}]}
  12 ore hold > expense:craft_input
120 spacemolt/craft {"outputs":[{"item_id":"steel","quantity":2}],"consumed":[{"item_id":"ore","quantity":9}]}
  hears crafting_update {"jobId":"j2","storage":"cargo","completed":true,"outputs":[{"itemId":"plate","quantity":1}]}
  9 ore hold > expense:craft_input
  2 steel revenue:crafting_output > hold
  1 plate revenue:crafting_output > hold
apart job ore 8
= 60 begin job:j1 as(job) goods(ore 8 hold:pilot-1) makes(steel 2)
= 60 begin job:j2 as(job) goods(ore 4 hold:pilot-1) makes(plate 1)
= 120 begin job:postgres:2 as(job) goods(ore 9 hold:pilot-1) makes(steel 2)
= 120 yield job:postgres:2 used(ore 9 job:postgres:2) goods(steel 2 hold:pilot-1) final(yes)
= 120 yield job:j2 used(ore 4 job:j2) goods(plate 1 hold:pilot-1) final(yes)
== a craft is cancelled by the command that begins one, and the arguments name the job
had 10 ore hold, 9 ore locker
60 spacemolt/craft {"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":14}]},"produces":[{"item_id":"steel","quantity":2}]}
  10 ore hold > expense:craft_input
120 spacemolt/craft {"kind":"cancel","refunded":{"inputs":[{"item_id":"ore","quantity":12}]}}
  args {"job_id":"j1"}
= 60 begin job:j1 as(job) goods(ore 10 hold:pilot-1, ore 4 locker:aurora:pilot-1) makes(steel 2)
= 120 use goods(ore 2 job:j1) into(waste)
= 120 move goods(ore 10 job:j1) to(hold:pilot-1)
= 120 move goods(ore 2 job:j1) to(locker:aurora:pilot-1)
= 120 close job:j1
== one answer cancels two jobs, and the plant keeps a part of the second
had 30 ore shelf, 8 ore hold, 1 cr wallet:pilot-2
60 spacemolt/craft {"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  8 ore hold > expense:craft_input
90 spacemolt/craft {"job_id":"j2","escrowed":{"inputs":[{"item_id":"ore","quantity":6}]},"produces":[{"item_id":"steel","quantity":2}]}
  6 ore shelf > stock:craft_wip:aurora
100 spacemolt/craft {"job_id":"j4","escrowed":{"inputs":[{"item_id":"ore","quantity":7}]},"produces":[{"item_id":"steel","quantity":2}]}
  7 ore shelf > stock:craft_wip:aurora
120 pilot-2 spacemolt_facility/job_cancel #dig {"results":[{"job_id":"j2","success":true,"refunded":{"inputs":[{"item_id":"ore","quantity":5}]}},{"job_id":"j1","success":true,"refunded":{"inputs":[{"item_id":"ore","quantity":8}]}},{"job_id":"j3","success":false},{"job_id":"j4","success":true}]}
  args {"job_ids":["j2","j1","j3"]}
  8 ore expense:craft_input > hold
  in postgres:N#job:3:j4
  7 ore stock:craft_wip:aurora > shelf
  in postgres:N#job:0:j2
  5 ore stock:craft_wip:aurora > shelf
  1 ore stock:craft_wip:aurora > expense:craft_input
= 60 begin job:j1 as(job) goods(ore 8 hold:pilot-1) makes(steel 2)
= 90 begin job:j2 as(job) goods(ore 6 aurora) makes(steel 2)
= 100 begin job:j4 as(job) goods(ore 7 aurora) makes(steel 2)
= 120 pilot-2 use goods(ore 1 job:j2) into(waste)
= 120 #dig pilot-2 move goods(ore 5 job:j2, ore 7 job:j4) to(aurora)
= 120 #dig pilot-2 move goods(ore 8 job:j1) to(hold:pilot-2)
= 120 #dig pilot-2 close job:j2
= 120 #dig pilot-2 close job:j4
= 120 #dig pilot-2 close job:j1
== a cancelled job whose answer says nothing gives everything back
had 30 ore shelf
60 spacemolt/craft {"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  8 ore shelf > stock:craft_wip:aurora
120 spacemolt_facility/job_cancel {"job_id":"j1"}
  in postgres:N#job:0:j1
  8 ore stock:craft_wip:aurora > shelf
= 60 begin job:j1 as(job) goods(ore 8 aurora) makes(steel 2)
= 120 move goods(ore 8 job:j1) to(aurora)
= 120 close job:j1
== parts that come back without a word end the job that held just as much
had 30 ore hold
60 spacemolt/craft {"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  8 ore hold > expense:craft_input
90 spacemolt/craft {"job_id":"j2","escrowed":{"inputs":[{"item_id":"ore","quantity":6}]},"produces":[{"item_id":"steel","quantity":2}]}
  6 ore hold > expense:craft_input
120 read
  6 ore expense:craft_input > hold
apart job ore 8
= 60 begin job:j1 as(job) goods(ore 8 hold:pilot-1) makes(steel 2)
= 90 begin job:j2 as(job) goods(ore 6 hold:pilot-1) makes(steel 2)
= 120 move goods(ore 6 job:j2) to(hold:pilot-1)
= 120 close job:j2
== a cancelled job that we do not know changes nothing, and parts that fit no job are found
had 30 ore hold
60 spacemolt/craft {"job_id":"j1","escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":2}]}
  8 ore hold > expense:craft_input
90 spacemolt_facility/job_cancel {"job_id":"j9"}
120 read
  5 ore expense:craft_input > hold
apart job ore 8
= 60 begin job:j1 as(job) goods(ore 8 hold:pilot-1) makes(steel 2)
= 120 gap how(found) goods(ore 5 hold:pilot-1)
== of two jobs that are cancelled after their first part one wastes the rest of its cost, and the parts of the other carry it
had 30 ore hold
60 spacemolt/craft {"results":[{"job_id":"j1","runs":2,"escrowed":{"inputs":[{"item_id":"ore","quantity":8}]},"produces":[{"item_id":"steel","quantity":1}]},{"job_id":"j2","runs":2,"escrowed":{"inputs":[{"item_id":"ore","quantity":6}]},"produces":[{"item_id":"plate","quantity":1}]}]}
  14 ore hold > expense:craft_input
90 observed
  hears crafting_update {"jobId":"j1","storage":"storage","completed":false,"outputs":[{"itemId":"steel","quantity":1}]}
  hears crafting_update {"jobId":"j2","storage":"storage","completed":false,"outputs":[{"itemId":"plate","quantity":1}]}
120 spacemolt_facility/job_cancel {"results":[{"job_id":"j1","refunded":{"inputs":[]}},{"job_id":"j2","refunded":{"inputs":[{"item_id":"ore","quantity":4}]}}]}
  1 cr expense:facility_labor:aurora > wallet
  in postgres:N#job:1:j2
  4 ore expense:craft_input > hold
= 60 begin job:j1 as(job) goods(ore 8 hold:pilot-1) makes(steel 2)
= 60 begin job:j2 as(job) goods(ore 6 hold:pilot-1) makes(plate 2)
= 90 yield job:j2 used(ore 6 job:j2) goods(plate 1 locker:aurora:pilot-1) left(1)
= 90 yield job:j1 used(ore 8 job:j1) goods(steel 1 locker:aurora:pilot-1) left(1)
= 120 close job:j1 into(waste)
= 120 yield job:j2 goods(ore 4 hold:pilot-1) how(salvaged) final(yes)
= 120 collect from(recovery:job) to(cash wallet:pilot-1 1)
== a cancelled commission whose refund no reading shows
had 9000 cr wallet, 9 steel hold, 2 ore hold
60 spacemolt_ship/commission_ship {"commission_id":"c1"}
  5000 cr wallet > asset:ship_commission
  6 steel hold > stock:commission_materials
  2 ore hold > stock:commission_materials
120 spacemolt_ship/cancel_commission {"refund":30,"materials_returned":[{"item_id":"steel","quantity":6}]}
  args {"id":"c1"}
apart commission cr -5000
apart commission steel -6
apart commission ore -2
= 60 begin commission:c1 as(build) goods(ore 2 hold:pilot-1, steel 6 hold:pilot-1) cash(wallet:pilot-1 5000)
= 120 spend by(escrow commission:c1 2000) into(waste)
= 120 use goods(ore 2 commission:c1) into(waste)
= 120 move cash(commission:c1 3000) to(wallet:pilot-1)
= 120 move goods(steel 6 commission:c1) to(locker:aurora:pilot-1)
= 120 close commission:c1
== a plant is built from goods and credits, then taken apart
had 100000 cr treasury, 5 steel shelf
60 spacemolt_facility/faction_build {"base_id":"aurora","facility_id":"f1","facility_type":"smelter"}
  25000 cr treasury > asset:ppe:facilities:aurora
  6000 cr equity:ppe_material_capitalization > asset:ppe:facilities_materials:aurora
  5 steel shelf > asset:ppe_materials:aurora
600 spacemolt_facility/faction_dismantle {"base_id":"aurora","facility_id":"f1"}
  3 steel asset:ppe_materials:aurora > shelf
= 60 begin build:facility:f1 as(build)
= 60 spend by(cash treasury 25000) into(build:facility:f1)
= 60 use goods(steel 5 aurora) into(build:facility:f1)
= 60 yield build:facility:f1 plant(facility:f1 smelter) final(yes)
= 600 gain how(salvaged) goods(steel 3 aurora)
= 600 close facility:f1 into(disposal)
== goods of a mission belong to the giver until they are handed in
60 spacemolt/accept_mission {"mission_id":"m1","reward":30,"replacement_cost":40}
  5 plate stock:carried_freight:pilot-1 > hold
600 spacemolt/complete_mission {"mission_id":"m1","credits_earned":30}
  3000 cr revenue:mission_or_bounty > wallet
  5 plate hold > stock:carried_freight:pilot-1
= 60 begin carried:m1 as(custody) goods(plate 5) promised(3000) exposed(4000)
= 600 move goods(plate 5 carried:m1)
= 600 earn services(mission) by(cash wallet:pilot-1 3000)
= 600 close carried:m1
== goods of a mission in the older words of ecdysis belong to the giver too
60 spacemolt/accept_mission {"mission_id":"m1"}
  5 plate revenue:mission_reward > hold
600 spacemolt/complete_mission {"mission_id":"m1"}
  5 plate hold > expense:cogs_volume
= 60 begin carried:m1 as(custody) goods(plate 5)
= 600 move goods(plate 5 carried:m1)
= 600 close carried:m1
== goods of others that are aboard at the start stay theirs
had 7 plate hold, -5 plate stock:carried_freight:pilot-1
600 spacemolt/complete_mission {"mission_id":"m1"}
  5 plate hold > stock:carried_freight:pilot-1
^ -0.001 pilot-1 begin carried:before:pilot-1 as(custody) goods(plate 5)
^ -0.001 open plant(ship:pilot-1 hauler ?)
^ -0.001 open goods(plate 2 hold:pilot-1 ?) basis(estimated)
= 600 move goods(plate 5 carried:before:pilot-1)
= 600 close carried:before:pilot-1
== a reading of a hold counts only what is ours
had 2 plate hold
60 spacemolt/accept_mission {"mission_id":"m1"}
  5 plate stock:carried_freight:pilot-1 > hold
look 600 pilot-1 {"credits":0,"fuel":0,"cargo":{"plate":7}}
= 60 begin carried:m1 as(custody) goods(plate 5)
= 600 @- #- count goods(plate 2 hold:pilot-1, fuel 0 tank:pilot-1) cash(0 wallet:pilot-1)
== freight that is only accepted pays nothing yet, and if it goes down with the ship its owner may want it back
had 40 fuel tank
60 spacemolt_shipping/accept {"shipment_id":"s1","shipper":"vega","reward":12,"contract":{"carrier_payout":12,"reserve_bonus":2}}
  6 plate stock:carried_freight:pilot-1 > hold
600 ship_lost @-
  6 plate hold > stock:carried_freight:pilot-1
  40 fuel tank > expense:casualty_or_disposal
= 60 begin carried:s1 <vega> as(custody) goods(plate 6) promised(1200)
= 600 @- lose cause(forfeit) goods(plate 6 carried:s1)
= 600 @- lose cause(casualty) plant(ship:pilot-1) goods(fuel 40 tank:pilot-1)
= 600 @- gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 600 @- close carried:s1
? 600 hold:pilot-1: goods of others are gone, and nobody says what we owe for them: 6 plate
== a mission that is given up in space gives its cargo back there
60 spacemolt/accept_mission {"mission_id":"m1"}
  5 plate stock:carried_freight:pilot-1 > hold
600 spacemolt/abandon_mission @- {"mission_id":"m1"}
  5 plate hold > stock:carried_freight:pilot-1
= 60 begin carried:m1 as(custody) goods(plate 5)
= 600 @hold:pilot-1 move goods(plate 5 carried:m1)
= 600 @- close carried:m1
== a gift to a stranger is help, though ecdysis keeps it under way, and a gift from one costs nothing
had 9 water hold
60 spacemolt_storage/deposit
  args {"target":"vega","item_id":"water","quantity":2}
  2 water hold > stock:gift_transit:aurora
90 observed
  hears gift_received {"senderId":"vega"}
  3 ore stock:gift_transit:aurora > locker
= 60 use <vega> goods(water 2 hold:pilot-1) into(aid)
= 90 gain <vega> how(given) goods(ore 3 locker:aurora:pilot-1)
apart gift ore 3
apart gift water -2
== a gift to one of our pilots only moves
had 9 water hold, 1 cr wallet:pilot-2
60 spacemolt_storage/deposit
  args {"target":"pilot-2","item_id":"water","quantity":2}
  2 water hold > stock:gift_transit:aurora
600 pilot-2 observed
  hears gift_received {"senderId":"pilot-1"}
  2 water stock:gift_transit:aurora > locker
= 60 move goods(water 2 hold:pilot-1) to(locker:aurora:pilot-2) seen(postgres:1, postgres:2, 600)
== a gift whose halves name nobody is found by what it holds
had 9 ore hold, 1 ore hold:pilot-2
60 spacemolt_storage/deposit
  3 ore hold > stock:gift_transit:aurora
90 pilot-2 spacemolt_storage/withdraw
  3 ore stock:gift_transit:aurora > hold
= 60 move goods(ore 3 hold:pilot-1) to(hold:pilot-2) seen(postgres:1, postgres:2, 90)
== a gift of goods and credits arrives in two parts
had 9 ore hold, 1 cr wallet:pilot-2, 1000 cr wallet
60 spacemolt_storage/deposit
  args {"target":"pilot-2"}
  5 ore hold > stock:gift_transit:aurora
  400 cr wallet > asset:transfer_control_out:fleet
90 pilot-2 observed
  5 ore stock:gift_transit:aurora > locker
120 pilot-2 observed
  400 cr asset:transfer_control_in:fleet > wallet
= 60 move goods(ore 5 hold:pilot-1) to(locker:aurora:pilot-2) seen(postgres:1, postgres:2, postgres:3, 120)
= 60 move cash(wallet:pilot-1 400) to(wallet:pilot-2) seen(postgres:1, postgres:2, postgres:3, 120)
== two gifts that cross on their way are two gifts
had 5 ore hold, 5 ore hold:pilot-2
60 spacemolt_storage/deposit
  args {"target":"pilot-2"}
  5 ore hold > stock:gift_transit:aurora
70 pilot-2 spacemolt_storage/deposit
  args {"target":"pilot-1"}
  5 ore hold > stock:gift_transit:aurora
80 observed
  hears gift_received {"senderId":"pilot-2"}
  5 ore stock:gift_transit:aurora > locker
90 pilot-2 observed
  hears gift_received {"senderId":"pilot-1"}
  5 ore stock:gift_transit:aurora > locker
= 60 move goods(ore 5 hold:pilot-1) to(locker:aurora:pilot-2) seen(postgres:1, postgres:4, 90)
= 70 pilot-2 move goods(ore 5 hold:pilot-2) to(locker:aurora:pilot-1) seen(postgres:2, postgres:3, 80)
== goods that one pilot sends and gets back only move
had 5 ore hold
60 spacemolt_storage/deposit
  5 ore hold > stock:gift_transit:aurora
90 spacemolt_storage/withdraw
  5 ore stock:gift_transit:aurora > locker
= 60 move goods(ore 5 hold:pilot-1) to(locker:aurora:pilot-1) seen(postgres:1, postgres:2, 90)
== credits from a stranger are help, and so are ours for one, each by name
had 1000 cr wallet
60 spacemolt_storage/withdraw
  with {"details":{"sender":"vega"}}
  400 cr asset:transfer_control_in:fleet > wallet
120 spacemolt_storage/deposit
  args {"target":"vega"}
  300 cr wallet > asset:transfer_control_out:fleet
apart gift cr 100
= 60 collect <vega> from(support) to(cash wallet:pilot-1 400)
= 120 spend <vega> by(cash wallet:pilot-1 300) into(aid)
== two late purchases that went into the locker before anybody looked there
had 5000 cr wallet
60 lost spacemolt/buy req=r1
90 read
  1200 cr wallet > nobody
100 late spacemolt/buy req=r1 {"item_id":"module","quantity":1,"total_cost":12,"delivered_to_storage":1}
160 lost spacemolt/buy req=r2
190 read
  1300 cr wallet > nobody
200 late spacemolt/buy req=r2 {"item_id":"module","quantity":1,"total_cost":13,"delivered_to_storage":1}
= 90 buy by(cash wallet:pilot-1 1200) goods(module 1 locker:aurora:pilot-1) seen(postgres:2, postgres:3, 100)
= 190 buy by(cash wallet:pilot-1 1300) goods(module 1 locker:aurora:pilot-1) seen(postgres:5, postgres:6, 200)
== parcels come back, with a name and without
had 9 ore hold
60 spacemolt_shipping/post {"shipment_id":"s1"}
  args {"target":"vega"}
  5 ore hold > stock:shipping_transit:aurora
90 spacemolt_shipping/post {"shipment_id":"s2"}
  3 ore hold > stock:shipping_transit:aurora
600 spacemolt_shipping/cancel {"shipment_id":"s1"}
  3 ore stock:shipping_transit:aurora > locker
900 spacemolt_shipping/cancel
  2 ore stock:shipping_transit:aurora > locker
950 spacemolt_shipping/cancel
  4 ore stock:shipping_transit:aurora > locker
apart shipment ore 4
= 60 begin shipment:s1 <vega> as(parcel) goods(ore 5 hold:pilot-1)
= 90 begin shipment:s2 as(parcel) goods(ore 3 hold:pilot-1)
= 600 move goods(ore 3 shipment:s1) to(locker:aurora:pilot-1)
= 900 move goods(ore 2 shipment:s1) to(locker:aurora:pilot-1)
= 900 close shipment:s1
= 950 gap how(found) goods(ore 4 locker:aurora:pilot-1)
== an offer that gives back more than it holds takes nothing from the offer of another pilot
had 9 ore hold, 9 ore hold:pilot-2
60 spacemolt_market/create_sell_order {"item_id":"ore","quantity_listed":5,"price_each":3}
  5 ore hold > expense:cogs_volume
  5 ore expense:cogs_volume > asks
90 pilot-2 spacemolt_market/create_sell_order {"item_id":"ore","quantity_listed":9,"price_each":3}
  9 ore hold > expense:cogs_volume
  9 ore expense:cogs_volume > asks
600 spacemolt_market/cancel_order
  4 ore asks > locker
  3 ore asks > hold
apart asks:aurora:pilot-1 ore 2
= 60 begin asks:aurora:pilot-1 as(ask) goods(ore 5 hold:pilot-1)
= 90 pilot-2 begin asks:aurora:pilot-2 as(ask) goods(ore 9 hold:pilot-2)
= 600 move goods(ore 4 asks:aurora:pilot-1) to(locker:aurora:pilot-1)
= 600 move goods(ore 1 asks:aurora:pilot-1) to(hold:pilot-1)
= 600 gap how(found) goods(ore 2 hold:pilot-1)
= 600 close asks:aurora:pilot-1
== a plant that is taken apart for credits is sold, and one that nobody knows only pays
had 100000 cr wallet
60 spacemolt_facility/build {"facility_id":"f1","facility_type":"smelter"}
  25000 cr wallet > asset:ppe:facilities:aurora
120 spacemolt_facility/upgrade {"facility_id":"f1"}
  3 steel asset:ppe_materials:aurora > shelf
600 spacemolt_facility/dismantle {"facility_id":"f1"}
  9000 cr asset:ppe:facilities:aurora > wallet
  1 steel asset:ppe_materials:aurora > shelf
660 spacemolt_facility/dismantle {"facility_id":"f2"}
  700 cr asset:ppe:facilities:aurora > wallet
720 spacemolt_facility/dismantle {"facility_id":"f3"}
  2 steel asset:ppe_materials:aurora > shelf
900 observed
  hears base_destroyed {"baseId":"aurora","attackerName":"vega"}
= 60 buy plant(facility:f1 smelter) by(cash wallet:pilot-1 25000)
= 120 gain how(salvaged) goods(steel 3 aurora)
= 600 gain how(salvaged) goods(steel 1 aurora)
= 600 sell plant(facility:f1) by(cash wallet:pilot-1 9000)
= 660 collect from(gain:disposal) to(cash wallet:pilot-1 700)
= 720 gain how(salvaged) goods(steel 2 aurora)
= 900 lose <vega> cause(combat) goods(steel 6 aurora)
== one mission is taken twice, and all of it is handed in while the ship is in space
60 spacemolt/accept_mission {"id":"m1"}
  5 plate stock:carried_freight:pilot-1 > hold
90 spacemolt/accept_mission {"id":"m1"}
  4 plate stock:carried_freight:pilot-1 > hold
600 spacemolt/complete_mission @- {"id":"m1","credits_earned":5}
  9 plate hold > stock:carried_freight:pilot-1
  500 cr revenue:mission_or_bounty > wallet
= 60 begin carried:m1 as(custody) goods(plate 5)
= 90 begin carried:postgres:2 as(custody) goods(plate 4)
= 600 @hold:pilot-1 move goods(plate 5 carried:m1, plate 4 carried:postgres:2)
= 600 @- earn services(mission) by(cash wallet:pilot-1 500)
= 600 @- close carried:m1
= 600 @- close carried:postgres:2
== a mission that is named gives back its own goods, and any other what the same ship holds
60 pilot-2 spacemolt/accept_mission {"mission_id":"m2"}
  3 plate stock:carried_freight:pilot-2 > hold
90 spacemolt/accept_mission {"mission_id":"m1"}
  3 plate stock:carried_freight:pilot-1 > hold
120 spacemolt/accept_mission {"mission_id":"m3"}
  3 plate stock:carried_freight:pilot-1 > hold
600 spacemolt/complete_mission {"mission_id":"m3"}
  3 plate hold > stock:carried_freight:pilot-1
900 spacemolt/complete_mission {"mission_id":"m9"}
  3 plate hold > stock:carried_freight:pilot-1
= 60 pilot-2 begin carried:m2 as(custody) goods(plate 3)
= 90 begin carried:m1 as(custody) goods(plate 3)
= 120 begin carried:m3 as(custody) goods(plate 3)
= 600 move goods(plate 3 carried:m3)
= 600 close carried:m3
= 900 move goods(plate 3 carried:m1)
= 900 close carried:m1
== of a parcel and two gifts that wait from an earlier file the gift that fits arrives, after the same from a stranger
cut 1 2
had 20 ore hold, 1 ore hold:pilot-2
30 spacemolt_shipping/post {"shipment_id":"s1"}
  5 ore hold > stock:shipping_transit:aurora
60 spacemolt_storage/deposit
  args {"target":"pilot-2"}
  3 ore hold > stock:gift_transit:aurora
90 spacemolt_storage/deposit
  args {"target":"pilot-2"}
  5 ore hold > stock:gift_transit:aurora
3650 pilot-2 observed
  hears gift_received {"senderId":"vega"}
  5 ore stock:gift_transit:aurora > locker
3700 pilot-2 observed
  5 ore stock:gift_transit:aurora > locker
apart gift ore 5
= 30 begin shipment:s1 as(parcel) goods(ore 5 hold:pilot-1)
= 60 begin gift:postgres:2 as(parcel) goods(ore 3 hold:pilot-1)
= 90 begin gift:postgres:3 as(parcel) goods(ore 5 hold:pilot-1)
= 3650 pilot-2 gain <vega> how(given) goods(ore 5 locker:aurora:pilot-2)
= 3700 pilot-2 move goods(ore 5 gift:postgres:3) to(locker:aurora:pilot-2)
= 3700 pilot-2 close gift:postgres:3
== a command whose answer came late is told once, at its own moment
had 5000 cr wallet
60 lost spacemolt/buy req=r1
  args {"id":"module","quantity":1}
  1200 cr wallet > nobody
300 late spacemolt/buy req=r1 {"fills":[{"quantity":1,"price_each":12,"counterparty":"kestrel"}],"item_id":"module","quantity":1,"total_cost":12}
  1 module revenue:purchase_volume > hold
  in postgres:N|suspense:postgres:1:0
  1200 cr nobody > expense:market_purchase ~postgres:1:0
look 200 pilot-1 {"credits":3800,"fuel":0}
= 60 buy <kestrel> by(cash wallet:pilot-1 1200) goods(module 1 hold:pilot-1) seen(postgres:1, postgres:2, 300)
= 200 @- #- count goods(fuel 0 tank:pilot-1) cash(3800 wallet:pilot-1)
== an amount whose answer never came stays reserved, and comes back when a reading shows it
had 5000 cr wallet, 5 ore hold, 2 water shelf
60 lost spacemolt/buy req=r1
65 read
90 read
  1200 cr wallet > nobody
  3 ore hold > nobody
  2 water shelf > nobody
120 read
  200 cr wallet > nobody
150 pilot-2 read
  3 ore nobody > hold
600 read
  1500 cr nobody > wallet
  3 ore nobody > hold
660 spacemolt_storage/deposit
  5 ore hold > shelf
= 90 begin lost:postgres:1:wallet:pilot-1 as(unresolved) cash(wallet:pilot-1 1200)
= 90 begin lost:postgres:1:hold:pilot-1 as(unresolved) goods(ore 3 hold:pilot-1)
= 90 gap how(missing) goods(water 2 aurora)
= 120 gap how(missing) cash(wallet:pilot-1 200)
= 150 pilot-2 gain <pilot-2> how(contributed) plant(ship:pilot-2 hauler ?)
= 150 pilot-2 gap how(found) goods(ore 3 hold:pilot-2)
= 600 move cash(wallet:pilot-1 lost:postgres:1:wallet:pilot-1 1200) to(wallet:pilot-1)
= 600 move goods(ore 3 hold:pilot-1 lost:postgres:1:hold:pilot-1) to(hold:pilot-1)
= 600 gap how(found) cash(wallet:pilot-1 300)
= 600 close lost:postgres:1:wallet:pilot-1
= 600 close lost:postgres:1:hold:pilot-1
= 660 move goods(ore 5 hold:pilot-1) to(aurora)
== a purchase whose money and goods were seen before the answer came
had 5000 cr wallet
60 lost spacemolt/buy req=r1
90 read
  1200 cr wallet > nobody
  1 module nobody > hold
300 late spacemolt/buy req=r1 {"fills":[{"quantity":1,"price_each":12,"counterparty":"kestrel"}],"item_id":"module","quantity":1,"total_cost":12}
  in postgres:N|suspense:postgres:2:0
  1200 cr nobody > expense:market_purchase ~postgres:2:0
= 90 buy <kestrel> by(cash wallet:pilot-1 1200) goods(module 1 hold:pilot-1) seen(postgres:2, postgres:3, 300)
== a loss that is seen before ecdysis notes that the answer is lost
had 5000 cr wallet
70 read
  1200 cr wallet > nobody
  1 module nobody > hold
  1 ore nobody > hold
90 lost spacemolt/buy req=r1
300 late spacemolt/buy req=r1 {"item_id":"module","quantity":1,"total_cost":12}
  with {"decisionAtMs":1800000060000}
= 70 buy by(cash wallet:pilot-1 1200) goods(module 1 hold:pilot-1) seen(postgres:1, postgres:3, 300)
= 70 gap how(found) goods(ore 1 hold:pilot-1) seen(postgres:1, postgres:3, 300)
== a late answer finds its own loss, whichever one ecdysis settles
had 9000 cr wallet
30 read
  300 cr wallet > nobody
60 lost spacemolt/buy req=r1
90 read
  1200 cr wallet > nobody
300 late spacemolt/buy req=r1 {"fills":[{"quantity":1,"price_each":8,"counterparty":"vega"},{"quantity":1,"price_each":4,"counterparty":"kestrel"}],"item_id":"module","quantity":2,"total_cost":12}
  2 module revenue:purchase_volume > hold
  in postgres:N|suspense:postgres:1:0
  300 cr nobody > expense:market_purchase ~postgres:1:0
  in postgres:N|suspense:postgres:3:0
  900 cr nobody > expense:market_purchase ~postgres:3:0
= 30 gap how(missing) cash(wallet:pilot-1 300)
= 90 buy <vega> by(cash wallet:pilot-1 800) goods(module 1 hold:pilot-1) seen(postgres:3, postgres:4, 300)
= 90 buy <kestrel> by(cash wallet:pilot-1 400) goods(module 1 hold:pilot-1) seen(postgres:3, postgres:4, 300)
== a purchase that the next answer swallowed
had 9000 cr wallet
60 lost spacemolt/buy req=r1
90 spacemolt/buy {"item_id":"water","quantity":5,"total_cost":5,"fills":[{"quantity":5,"price_each":1,"counterparty":"vega"}]}
  1700 cr wallet > expense:market_purchase
  5 water revenue:purchase_volume > hold
  1 module revenue:purchase_volume > hold
300 late spacemolt/buy req=r1 {"item_id":"module","quantity":1,"total_cost":12,"fills":[{"quantity":1,"price_each":12,"counterparty":"kestrel"}]}
= 90 buy <vega> by(cash wallet:pilot-1 500) goods(water 5 hold:pilot-1) seen(postgres:2, postgres:3, 300)
= 90 buy <kestrel> by(cash wallet:pilot-1 1200) goods(module 1 hold:pilot-1) seen(postgres:2, postgres:3, 300)
== a late refuel buys the fuel that its reading finds, not what only moves
had 9000 cr wallet, 5 fuel tank, 1 ore hold
60 lost spacemolt/refuel req=r1
90 read
  500 cr wallet > nobody
  1 ore hold > nobody
  1 ore nobody > locker
  10 fuel nobody > tank
  40 cr revenue:faction_treasury_unattributed > treasury
300 late spacemolt/refuel req=r1 {"cost":5}
  in postgres:N|suspense:postgres:2:0
  500 cr nobody > expense:fuel_purchase ~postgres:2:0
= 90 buy by(cash wallet:pilot-1 500) goods(fuel 10 tank:pilot-1) seen(postgres:2, postgres:3, 300)
= 90 move goods(ore 1 hold:pilot-1) to(locker:aurora:pilot-1) seen(postgres:2, postgres:3, 300)
= 90 gap how(found) cash(treasury 40) seen(postgres:2, postgres:3, 300)
== a late answer takes its part of what vanished since the command, and nothing of an offer or of another purchase
had 9000 cr wallet
30 read
  1200 cr wallet > nobody
60 lost spacemolt/buy req=r1
70 read
  200 cr wallet > nobody
80 spacemolt_market/create_buy_order {"item_id":"module","order_id":"b1","quantity":3,"price_each":12,"quantity_filled":2,"total_spent":30}
  4200 cr wallet > expense:market_purchase
  1200 cr expense:market_purchase > bids
  2 module revenue:purchase_volume > locker
90 read
  1500 cr wallet > nobody
  1 module nobody > hold
  3 ore nobody > hold
300 late spacemolt/buy req=r1 {"fills":[{"quantity":1,"price_each":12,"counterparty":"kestrel"}],"item_id":"module","quantity":1,"total_cost":12}
= 30 gap how(missing) cash(wallet:pilot-1 1200)
= 70 gap how(missing) cash(wallet:pilot-1 200)
= 80 buy by(cash wallet:pilot-1 3000) goods(module 2 locker:aurora:pilot-1)
= 80 begin bids:pilot-1 as(bid) cash(wallet:pilot-1 1200)
= 90 buy <kestrel> by(cash wallet:pilot-1 1200) goods(module 1 hold:pilot-1) seen(postgres:5, postgres:6, 300)
= 90 gap how(found) goods(ore 3 hold:pilot-1) seen(postgres:5, postgres:6, 300)
= 90 gap how(missing) cash(wallet:pilot-1 300) seen(postgres:5, postgres:6, 300)
== a late answer looks no further than the next change of the wallet, or of the goods it names
had 9000 cr wallet, 5 module hold
60 lost spacemolt/buy req=r1
300 late spacemolt/buy req=r1 {"item_id":"module","quantity":1,"total_cost":12,"faction_order":null}
310 read
  500 cr nobody > wallet
  2 module hold > nobody
320 read
  1200 cr wallet > nobody
  1 module nobody > hold
= 300 buy by(cash wallet:pilot-1 1200) goods(module 1 hold:pilot-1)
= 300 gap how(found) cash(wallet:pilot-1 1200)
= 300 gap how(missing) goods(module 1 hold:pilot-1)
= 310 gap how(found) cash(wallet:pilot-1 500)
= 310 gap how(missing) goods(module 2 hold:pilot-1)
= 320 gap how(found) goods(module 1 hold:pilot-1)
= 320 gap how(missing) cash(wallet:pilot-1 1200)
== what looked like a move was a purchase
had 5000 cr wallet
60 lost spacemolt/buy req=r1
90 read
  1200 cr wallet > nobody
  1200 cr nobody > treasury
300 late spacemolt/buy req=r1 {"item_id":"module","quantity":1,"total_cost":12}
  1 module revenue:purchase_volume > hold
= 90 buy by(cash wallet:pilot-1 1200) goods(module 1 hold:pilot-1) seen(postgres:2, postgres:3, 300)
= 90 gap how(found) cash(treasury 1200) seen(postgres:2, postgres:3, 300)
== a late answer whose goods went into a locker, and which names no price
had 5000 cr wallet
60 lost spacemolt/buy req=r1
90 read
  1200 cr wallet > nobody
300 late spacemolt/buy req=r1 {"item_id":"module","quantity":1}
  args {"id":"module","quantity":1,"deliver_to":"storage"}
  in postgres:N|suspense:postgres:2:0
  1200 cr nobody > expense:market_purchase ~postgres:2:0
= 90 buy by(cash wallet:pilot-1 1200) goods(module 1 locker:aurora:pilot-1) seen(postgres:2, postgres:3, 300)
== a late sale that offers the rest, at the station where the command was given
had 1000 cr wallet, 10 ore hold
60 lost spacemolt_market/create_sell_order @borealis req=r1
90 read
  10 ore hold > nobody
  800 cr nobody > wallet
300 late spacemolt_market/create_sell_order req=r1 {"item_id":"ore","order_id":"a1","quantity":10,"price_each":5,"listing_fee":2,"quantity_listed":8,"quantity_filled":2,"total_earned":10}
  with {"requestBaseId":"borealis"}
= 90 sell goods(ore 2 hold:pilot-1) by(cash wallet:pilot-1 1000) seen(postgres:2, postgres:3, 300)
= 90 begin asks:borealis:pilot-1 as(ask) goods(ore 8 hold:pilot-1) seen(postgres:2, postgres:3, 300)
= 90 spend by(cash wallet:pilot-1 200) into(fee:listing) seen(postgres:2, postgres:3, 300)
== a cancelled offer comes back into the hold when the answer says so
had 9 ore hold
30 spacemolt/create_sell_order {"order_id":"o1","item_id":"ore","quantity":4,"price_each":5}
  4 ore hold > asks
60 lost spacemolt_market/cancel_order req=r1
90 read
  4 ore nobody > hold
300 late spacemolt_market/cancel_order req=r1 {"delivered_to":"cargo","returned_items":{"item_id":"ore","quantity":4}}
= 30 begin asks:aurora:pilot-1 as(ask) goods(ore 4 hold:pilot-1)
= 90 move goods(ore 4 asks:aurora:pilot-1) to(hold:pilot-1) seen(postgres:3, postgres:4, 300)
= 90 close asks:aurora:pilot-1 seen(postgres:3, postgres:4, 300)
== a late bid with its tax, and a late cancel, each seen in one reading
had 100000 cr wallet
60 lost spacemolt_market/create_buy_order req=r1
90 read
  9450 cr wallet > nobody
  9000 cr nobody > bids
300 late spacemolt_market/create_buy_order req=r1 {"item_id":"water","order_id":"b1","quantity":10,"price_each":9,"quantity_filled":0,"remaining":10,"remaining_escrowed":94.5}
360 lost spacemolt_market/cancel_order req=r2
390 read
  9450 cr nobody > wallet
  9000 cr bids > nobody
600 late spacemolt_market/cancel_order req=r2 {"returned_credits":94.5}
= 90 begin bids:pilot-1 as(bid) cash(wallet:pilot-1 9450) seen(postgres:2, postgres:3, 300)
= 390 move cash(bids:pilot-1 9450) to(wallet:pilot-1) seen(postgres:5, postgres:6, 600)
= 390 close bids:pilot-1 seen(postgres:5, postgres:6, 600)
== a late answer about an offer of the faction says nothing about the pilot
had 9 ore hold
60 lost spacemolt_market/cancel_order req=r1
90 read
  300 cr nobody > wallet
300 late spacemolt_market/cancel_order req=r1 {"faction_order":true,"returned_credits":3,"returned_items":{"item_id":"ore","quantity":0}}
400 late spacemolt_faction_commerce/create_buy_order {"item_id":"ore","quantity":1,"total_spent":3}
= 90 gap how(found) cash(wallet:pilot-1 300)
== a late answer moves what vanished into what it pays for, and a second payment follows
had 5000 cr wallet
60 lost spacemolt_ship/commission_ship req=r1
90 read
  4000 cr wallet > nobody
300 late spacemolt_ship/commission_ship req=r1 {"commission_id":"c1","total_cost":40}
  in postgres:N|suspense:postgres:2:0
  4000 cr nobody > asset:ship_commission ~postgres:2:0
400 spacemolt_ship/supply_commission {"commission_id":"c1"}
  500 cr wallet > asset:ship_commission
= 90 begin commission:c1 as(build) cash(wallet:pilot-1 4000) seen(postgres:2, postgres:3, 300)
= 400 move cash(wallet:pilot-1 500) to(commission:c1)
== a withdrawal that a reading explained already is told once
had 20 ore shelf
60 lost spacemolt_storage/withdraw req=r1
90 read
  2 ore shelf > hold
300 late spacemolt_storage/withdraw req=r1 {"item_id":"ore","quantity":2}
  args {"target":"faction","item_id":"ore","quantity":2}
= 90 move goods(ore 2 aurora) to(hold:pilot-1) seen(postgres:2, postgres:3, 300)
== a withdrawal that only the late answer explains
had 20 ore shelf
60 lost spacemolt_storage/withdraw req=r1
300 late spacemolt_storage/withdraw req=r1 {"item_id":"ore","quantity":2}
  args {"source":"faction","item_id":"ore","quantity":2}
360 read
  2 ore nobody > hold
420 read
  in station-storage:aurora:postgres:N
  2 ore shelf > expense:lockbox_shrinkage_volume:aurora
= 300 move goods(ore 2 aurora) to(hold:pilot-1) seen(postgres:2, postgres:3, postgres:4, 420)
== a late payment into the treasury, beside that of another pilot
had 1000 cr wallet, 5000 cr treasury, 900 cr wallet:pilot-2
60 lost spacemolt_storage/deposit req=r1
70 pilot-2 spacemolt_storage/deposit
  400 cr wallet > asset:transfer_control_out:treasury
90 read
  400 cr wallet > nobody
  400 cr nobody > treasury
300 late spacemolt_storage/deposit req=r1 {"amount":4}
  args {"target":"faction","credits":4}
= 70 pilot-2 move cash(wallet:pilot-2 400) to(treasury)
= 90 move cash(wallet:pilot-1 400) to(treasury) seen(postgres:3, postgres:4, 300)
== a late payment out of the treasury, which is not counted yet
had 5000 cr treasury
60 lost spacemolt_storage/withdraw req=r1
90 read
  400 cr nobody > wallet
300 late spacemolt_storage/withdraw req=r1 {"amount":4}
  args {"target":"faction","credits":4}
= 90 move cash(treasury 400) to(wallet:pilot-1) seen(postgres:2, postgres:3, 300)
== a late deposit into the own locker, beside a known one into the shelf
had 9 ore hold
60 lost spacemolt_storage/deposit req=r1
90 spacemolt_storage/deposit
  5 ore hold > shelf
  3 ore hold > nobody
300 late spacemolt_storage/deposit req=r1 {"item_id":"ore","quantity":3}
  args {"target":"self","item_id":"ore","quantity":3}
= 90 move goods(ore 5 hold:pilot-1) to(aurora) seen(postgres:2, postgres:3, 300)
= 90 move goods(ore 3 hold:pilot-1) to(locker:aurora:pilot-1) seen(postgres:2, postgres:3, 300)
== credits and goods that a late answer sent to another of our pilots
had 1000 cr wallet, 9 ore hold
60 lost spacemolt_storage/deposit req=r1
90 read
  400 cr wallet > nobody
  5 ore hold > nobody
300 late spacemolt_storage/deposit req=r1 {"results":[{"item_id":"ore","quantity":5},{"item_id":"credits","quantity":4,"credits_sent":4},{"item_id":"fuel","quantity":1}]}
  args {"target":"pilot-2","item_id":"ore","quantity":5,"credits":4}
apart gift ore 5
apart gift cr 400
= 90 begin gift:postgres:2 as(parcel) goods(ore 5 hold:pilot-1) cash(wallet:pilot-1 400) seen(postgres:2, postgres:3, 300)
== a command that the game refused later took nothing
had 5000 cr wallet
60 lost spacemolt/buy req=r1
90 read
  300 cr wallet > nobody
300 late spacemolt/buy req=r1 {"item_id":"module","quantity":1,"total_cost":3}
  with {"outcome":"refused"}
= 90 gap how(missing) cash(wallet:pilot-1 300)
== a command that failed at once explains nothing later, and neither does a note that an answer is missing
had 9000 cr wallet
50 signal {"signal":"command_uncertain","detail":{"tool":"spacemolt","action":"buy","outcome":"ambiguous","requestId":"r1"}}
60 spacemolt/buy {"item_id":"module","quantity":1,"total_cost":12}
  with {"outcome":"refused"}
90 read
  1200 cr wallet > nobody
= 90 gap how(missing) cash(wallet:pilot-1 1200)
== a bounty explains what the treasury lost before
had 5000 cr treasury
60 nobody spacemolt_faction/info
  4000 cr treasury > expense:faction_treasury_unattributed
300 spacemolt/pay_bounty {"paid_from":"faction","amount_paid":40}
  in postgres:N|suspense:postgres:1:0
  4000 cr expense:faction_treasury_unattributed > expense:tax_and_bounty ~postgres:1:0
= 60 nobody spend <empire> by(cash treasury 4000) into(penalty:bounty) seen(postgres:1, postgres:2, 300)
== a bounty explains what the treasury lost in an earlier file
cut 1 2
had 5000 cr treasury
60 nobody spacemolt_faction/info
  4000 cr treasury > expense:faction_treasury_unattributed
3700 spacemolt/pay_bounty {"paid_from":"faction","amount_paid":40}
  in postgres:N|suspense:postgres:1:0
  4000 cr expense:faction_treasury_unattributed > expense:tax_and_bounty ~postgres:1:0
= 60 nobody gap how(missing) cash(treasury 4000)
= 3700 spend <empire> by(cash treasury 4000) into(penalty:bounty)
= 3700 gap how(found) cash(treasury 4000)
== an offer that ran out comes back in the reading that no longer shows it
had 5 ore hold
60 spacemolt_market/create_sell_order {"item_id":"ore","quantity_listed":5,"price_each":3}
  5 ore hold > expense:cogs_volume
  5 ore expense:cogs_volume > asks
120 read
  5 ore asks > nobody
  5 ore nobody > locker
= 60 begin asks:aurora:pilot-1 as(ask) goods(ore 5 hold:pilot-1)
= 120 move goods(ore 5 asks:aurora:pilot-1) to(locker:aurora:pilot-1)
= 120 close asks:aurora:pilot-1
== an answer that explains a reading of the shelf comes before it
had 20 water shelf
60 read
  in station-storage:aurora:postgres:N
  10 water shelf > expense:lockbox_shrinkage_volume:aurora
  in station-storage:aurora:postgres:1|postgres:2
  10 water expense:lockbox_shrinkage_volume:aurora > shelf
120 spacemolt_storage/withdraw
  10 water shelf > hold
= 59.999 move goods(water 10 aurora) to(hold:pilot-1)
== what a count of a shelf lacks has the order, the station and the proof of its posting
had 20 water shelf:borealis
60 nobody read @borealis #keep
  in station-storage:borealis:postgres:N
  4 water shelf > expense:lockbox_shrinkage_volume:borealis
= 60 @borealis #keep nobody gap how(missing) goods(water 4 borealis) seen(postgres:1, 60)
== cargo that is unloaded in the moment of the last cost leaves that cost to the job
had 20 fuel tank
60 spacemolt/travel @-
  2 fuel tank > expense:fuel_burn
300 spacemolt/mine @-
  5 ore revenue:extraction_volume > hold
600 spacemolt/travel
  3 fuel tank > expense:fuel_burn
600 spacemolt_storage/deposit
  5 ore hold > shelf
= 60 @- begin trip:postgres:1 as(run) with(ship:pilot-1)
= 60 @- use goods(fuel 2 tank:pilot-1) into(trip:postgres:1 fuel)
= 300 @- gain how(mined) goods(ore 5 hold:pilot-1)
= 600 use goods(fuel 3 tank:pilot-1) into(trip:postgres:1 fuel)
= 600 move goods(ore 5 hold:pilot-1) to(aurora)
= 600 close trip:postgres:1 into(kind)
== what ecdysis writes only to compare is no money
had 500 cr wallet
apart wallet:pilot-1 cr -300
60 read
  v1_shadow_tap 300 cr nobody > wallet
== credits from before the books come back into the treasury
had 1100 cr asset:cash:restricted_reserve
60 nobody spacemolt_faction/info
  1100 cr revenue:faction_treasury_unattributed > treasury
  in prior_cash_release:postgres:N
  1100 cr asset:cash:restricted_reserve > revenue:faction_treasury_unattributed
= 60 nobody move cash(prior-cash 1100) to(treasury)
== an old bounty is a debt, and paying it is no new cost
had 100000 cr treasury, -5000 cr liability:payable:tax_and_bounty
60 spacemolt/pay_bounty {"paid_from":"faction","amount_paid":40}
  4000 cr treasury > expense:tax_and_bounty
  in bounty_prior_settle:posting:6
  4000 cr expense:tax_and_bounty > liability:payable:tax_and_bounty
= 60 pay from(cash treasury 4000) to(payable bounties empire 4000)
== a message names the bounty in a rise that a reading shows a moment later
60 observed
  hears pirate_destroyed {"creditsEarned":50,"reserveBonus":5}
65 read
  5500 cr nobody > wallet
= 60 collect <reserve> from(support) to(cash wallet:pilot-1 500) seen(postgres:1, postgres:2, 65)
= 60 earn services(bounty) by(cash wallet:pilot-1 5000) seen(postgres:1, postgres:2, 65)
== a message that no reading of its wallet shows is a question, and takes nothing of the treasury or of a sale a moment later
had 7 ore hold
60 observed
  hears pirate_destroyed {"creditsEarned":50}
  5000 cr nobody > treasury
66 spacemolt/sell {"item_id":"ore","quantity_sold":7,"total_earned":70}
  7000 cr revenue:market_sale > wallet
  7 ore hold > expense:cogs_volume
= 60 gap how(found) cash(treasury 5000)
= 66 sell goods(ore 7 hold:pilot-1) by(cash wallet:pilot-1 7000)
? 60 wallet:pilot-1: a message names a sum that no reading shows: 5000
== a message that names more than its reading shows is a question, and the money of a sale is no answer
had 9 ore hold
60 spacemolt/sell {"item_id":"ore","quantity_sold":9,"total_earned":50}
  hears pirate_destroyed {"creditsEarned":50}
  5000 cr revenue:market_sale > wallet
  9 ore hold > expense:cogs_volume
  3000 cr nobody > wallet
= 60 sell goods(ore 9 hold:pilot-1) by(cash wallet:pilot-1 5000)
= 60 gap how(found) cash(wallet:pilot-1 3000)
? 60 wallet:pilot-1: a message names a sum that no reading shows: 5000
== a message explains its part of its own reading, not what another reading found
60 observed
  hears pirate_destroyed {"creditsEarned":50}
  5500 cr nobody > wallet
65 read
  5000 cr nobody > wallet
= 60 earn services(bounty) by(cash wallet:pilot-1 5000)
= 60 gap how(found) cash(wallet:pilot-1 500)
= 65 gap how(found) cash(wallet:pilot-1 5000)
== a message explains nothing that is more than ten seconds away
45 read
  5000 cr nobody > wallet
60 observed
  hears pirate_destroyed {"creditsEarned":50}
75 read
  5000 cr nobody > wallet
= 45 gap how(found) cash(wallet:pilot-1 5000)
= 75 gap how(found) cash(wallet:pilot-1 5000)
? 60 wallet:pilot-1: a message names a sum that no reading shows: 5000
== the answer to a dock names the fare, and a message beside it says the same
60 spacemolt/dock {"passenger_arrivals":{"delivered":1,"fare_collected":11,"reserve_bonus":1}}
  1200 cr revenue:passenger_fare > wallet
120 spacemolt/dock {"passenger_arrivals":{"delivered":1,"fare_collected":13}}
  hears passenger_arrivals {"delivered":1,"fareCollected":13}
  1300 cr revenue:passenger_fare > wallet
= 60 collect <reserve> from(support) to(cash wallet:pilot-1 100)
= 60 earn <citizens> services(fare) by(cash wallet:pilot-1 1100)
= 120 earn <citizens> services(fare) by(cash wallet:pilot-1 1300)
== fuel from one of our pilots only moves, and fuel from the own locker is no answer to the message
had 30 fuel tank:pilot-2, 1 fuel tank, 5 fuel locker
60 pilot-2 spacemolt/refuel
  args {"target":"pilot-1"}
  8 fuel tank > nobody
70 observed
  hears refueled_by {"sourcePlayerId":"pilot-2","fuel":8}
  8 fuel nobody > tank
300 spacemolt_storage/withdraw
  hears refueled_by {"sourcePlayerId":"pilot-2","fuel":5}
  5 fuel locker > tank
= 60 pilot-2 move goods(fuel 8 tank:pilot-2) to(tank:pilot-1) seen(postgres:1, postgres:2, 70)
= 300 move goods(fuel 5 locker:aurora:pilot-1) to(tank:pilot-1)
? 300 tank:pilot-1: a message names a sum that no reading shows: 5 fuel
== only the fuel of a refuelling goes to the other ship
had 30 fuel tank, 5 ore hold, 1 fuel tank:pilot-2
60 spacemolt/refuel
  args {"target":"pilot-2"}
  8 fuel tank > nobody
  2 ore hold > nobody
70 pilot-2 observed
  hears refueled_by {"sourcePlayerId":"pilot-1","fuel":8}
  8 fuel nobody > tank
= 60 move goods(fuel 8 tank:pilot-1) to(tank:pilot-2) seen(postgres:1, postgres:2, 70)
= 60 gap how(missing) goods(ore 2 hold:pilot-1) seen(postgres:1, postgres:2, 70)
== a pilot who is named by name is ours, and a name with odd letters is written safely
had 30 fuel tank:pilot-2, 9 ore hold, 1 fuel tank:pilot-9
row pilot_checkpoints {"pilot_id":"pilot-9","name":"Petrel"}
60 pilot-2 spacemolt/refuel
  args {"target":"pilot-9"}
  8 fuel tank > nobody
70 pilot-9 observed
  hears refueled_by {"sourceUsername":"pilot-2","fuel":8}
  8 fuel nobody > tank
120 spacemolt/sell {"item_id":"ore","quantity_sold":2,"total_earned":10,"fills":[{"quantity":2,"price_each":5,"counterparty":"Star Trader"}]}
  1000 cr revenue:market_sale > wallet
  2 ore hold > expense:cogs_volume
= 60 pilot-2 move goods(fuel 8 tank:pilot-2) to(tank:pilot-9) seen(postgres:1, postgres:2, 70)
= 120 sell <Star.20Trader> goods(ore 2 hold:pilot-1) by(cash wallet:pilot-1 1000)
== ids with odd letters are written safely, everywhere the same
had 900 cr wallet:pilot-7'x, 3 ore locker:pilot-7'x
60 pilot-7'x #dig&sell spacemolt/pay_bounty
  500 cr wallet > expense:tax_and_bounty
look 90 pilot-7'x {"credits":400,"fuel":2}
shelf 120 aurora personal_storage pilot-7'x {"ore":3}
hour 0 pilot-7'x dig&sell 3600 3600
order dig&sell {"pilots":1}
order part {"parent":"dig&sell"}
= 60 #dig.26sell pilot-7.27x spend <empire> by(cash wallet:pilot-7.27x 500) into(penalty:bounty)
= 90 @- #- pilot-7.27x count goods(fuel 2 tank:pilot-7.27x) cash(400 wallet:pilot-7.27x)
= 120 @- #- nobody count goods(ore 3 locker:aurora:pilot-7.27x)
= 3599.999 @- #dig.26sell pilot-7.27x work ship:pilot-7.27x time(work 3600000)
== a ship goes down with what is aboard, with its modules and its insurance
had 1000 cr wallet, 40 fuel tank, 3 scrap hold, 1 module hold
30 spacemolt/install_mod
  1 module hold > expense:ship_fitting
60 spacemolt_salvage/insure {"premium":5}
  500 cr wallet > expense:insurance_premium
600 ship_lost
  hears player_died {"cause":"pirate","wreckId":"w1","killerName":"raider-2","cloneCost":5,"insurancePayout":200}
  19500 cr revenue:insurance_payout > wallet
  40 fuel tank > expense:casualty_or_disposal
  3 scrap hold > expense:casualty_or_disposal
700 read ship=scout
= 30 move goods(module 1 hold:pilot-1) to(ship:pilot-1)
= 60 begin cover:postgres:2 <insurer> as(prepaid) cash(wallet:pilot-1 500) dueMs(1800604860000)
= 600 close cover:postgres:2 into(premium)
= 600 lose <pirates> cause(pirate) plant(ship:pilot-1) goods(fuel 40 tank:pilot-1, scrap 3 hold:pilot-1) cash(wallet:pilot-1 500)
= 600 gain <reserve> plant(ship:pilot-1:2 scout) how(given)
= 600 collect <insurer> from(recovery:insurance) to(cash wallet:pilot-1 20000)
== a loss that is told twice happens once
had 40 fuel tank
600 ship_lost
  40 fuel tank > expense:casualty_or_disposal
660 observed
  hears player_died {"cause":"combat","wreckId":"w1","killerName":"vega"}
= 600 lose cause(casualty) plant(ship:pilot-1) goods(fuel 40 tank:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 hauler) how(given)
== a loss that only a message tells takes what was aboard, and the next reading shows the fuel of the new ship
had 40 fuel tank, 3 scrap hold
60 spacemolt/accept_mission {"mission_id":"m1"}
  2 scrap stock:carried_freight:pilot-1 > hold
  1 plate stock:carried_freight:pilot-1 > hold
600 observed ship=-
  hears player_died {"cause":"combat","wreckId":"w1","killerName":"vega"}
900 read
  20 fuel tank > nobody
  5 scrap hold > nobody
  1 plate hold > nobody
  5 ore nobody > locker
= 60 begin carried:m1 as(custody) goods(plate 1, scrap 2)
= 600 lose <vega> cause(combat) plant(ship:pilot-1) goods(plate 1 carried:m1, scrap 2 carried:m1, scrap 3 hold:pilot-1, fuel 40 tank:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 hauler) how(given)
= 600 close carried:m1
= 600.001 gain <reserve> how(given) goods(fuel 20 tank:pilot-1)
= 900 gap how(found) goods(ore 5 locker:aurora:pilot-1)
? 600 hold:pilot-1: goods of others are gone, and nobody says what we owe for them: 1 plate
? 600 hold:pilot-1: goods of others are gone, and nobody says what we owe for them: 2 scrap
== a count at the moment of a loss may show the old ship, so it only counts the wallet
had 40 fuel tank, 3 scrap hold
600 observed
  hears player_died {"cause":"self_destruct","wreckId":"w1"}
look 600 pilot-1 {"credits":0,"fuel":40,"cargo":{"scrap":3}}
= 600 lose cause(self_destruct) plant(ship:pilot-1) goods(scrap 3 hold:pilot-1, fuel 40 tank:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 600 @- #- count cash(0 wallet:pilot-1)
== a count after a loss shows the fuel of the new ship
had 40 fuel tank, 3 scrap hold
600 observed
  hears player_died {"cause":"self_destruct","wreckId":"w1"}
look 900 pilot-1 {"credits":0,"fuel":20,"cargo":{"ore":2}}
apart hold:pilot-1 scrap -3
apart tank:pilot-1 fuel -20
= 600 lose cause(self_destruct) plant(ship:pilot-1) goods(scrap 3 hold:pilot-1, fuel 40 tank:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 600.001 @- #- gain <reserve> how(given) goods(fuel 20 tank:pilot-1)
= 900 @- #- count goods(fuel 20 tank:pilot-1, ore 2 hold:pilot-1) cash(0 wallet:pilot-1)
== a loss that only a message tells, and a new ship with more fuel than was bought for it
had 4 fuel tank, 900 cr wallet
600 observed
  hears player_died {"cause":"self_destruct","wreckId":"w1"}
700 observed ship=-
  hears crafting_update {"storage":"cargo","outputs":[{"itemId":"steel","quantity":2}]}
  5 cr nobody > wallet
900 spacemolt/refuel
  300 cr wallet > expense:fuel_purchase
  6 fuel revenue:purchase_volume > tank
  10 fuel nobody > tank
  1 fuel nobody > locker
= 600 lose cause(self_destruct) plant(ship:pilot-1) goods(fuel 4 tank:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 hauler) how(given)
= 700 open goods(steel 2 hold:pilot-1 ?) basis(estimated)
= 700 gap how(found) cash(wallet:pilot-1 5)
= 600.001 gain <reserve> how(given) goods(fuel 14 tank:pilot-1)
= 900 buy by(cash wallet:pilot-1 300) goods(fuel 6 tank:pilot-1)
= 900 gap how(found) goods(fuel 1 locker:aurora:pilot-1)
? 700 hold:pilot-1: a job delivered, and nobody saw it begin: 2 steel
== what goes down later has the cause of the loss, for an hour
until 2
had 5 scrap locker
600 ship_lost
  hears player_died {"cause":"pirate","wreckId":"w1"}
900 observed
  2 scrap locker > expense:casualty_or_disposal
4300 observed
  1 scrap locker > expense:casualty_or_disposal
= 600 lose <pirates> cause(pirate) plant(ship:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 hauler) how(given)
= 900 lose cause(pirate) goods(scrap 2 locker:aurora:pilot-1)
= 4300 lose cause(casualty) goods(scrap 1 locker:aurora:pilot-1)
== a pilot whom a loss leaves with exactly 100 credits was helped, but not to the reward of the same moment
had 3000 cr wallet
600 ship_lost
  2000 cr revenue:mission_or_bounty > wallet
  5000 cr revenue:insurance_payout > wallet
= 600 lose cause(casualty) plant(ship:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 600 collect <reserve> from(grant) to(cash wallet:pilot-1 5000)
= 600 earn services(mission) by(cash wallet:pilot-1 2000)
== a clone may cost more than the insurance pays
had 1000 cr wallet
600 ship_lost
  hears player_died {"cloneCost":5,"insurancePayout":2}
  300 cr wallet > expense:casualty_or_disposal
= 600 lose cause(casualty) plant(ship:pilot-1) cash(wallet:pilot-1 500)
= 600 gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 600 collect <insurer> from(recovery:insurance) to(cash wallet:pilot-1 200)
== a loss whose sums the wallet does not show
had 1000 cr wallet, 40 fuel tank
600 ship_lost
  hears player_died {"cause":"pirate","cloneCost":10,"insurancePayout":50}
  3500 cr revenue:insurance_payout > wallet
  40 fuel tank > expense:casualty_or_disposal
= 600 lose <pirates> cause(pirate) plant(ship:pilot-1) goods(fuel 40 tank:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 600 gap how(found) cash(wallet:pilot-1 3500)
? 600 wallet:pilot-1: a message names a sum that no reading shows: 6000
== a pilot buys a ship, fits it, goes back to the old one, sells the new one with its module and buys it again
had 100000 cr wallet, 1 module hold
60 spacemolt_ship/buy_listed_ship {"price":90,"seller":"vega","ship_id":"s2","class_id":"scout"}
  9000 cr wallet > expense:market_purchase
120 spacemolt/install_mod ship=scout
  1 module hold > expense:ship_fitting
180 spacemolt_ship/switch_ship {"active_ship_id":"s1","stored_ship_id":"s2","class_id":"hauler"}
240 spacemolt_ship/sell_ship_to_order {"ship_id":"s2"}
  legs cr wallet 9700 revenue:market_sale -10000 expense:exchange_or_service_fee 300
300 spacemolt_ship/buy_listed_ship {"ship_id":"s2","class_id":"scout"}
  8000 cr wallet > expense:market_purchase
= 60 buy <vega> plant(ship:s2 scout) by(cash wallet:pilot-1 9000)
= 120 move goods(module 1 hold:pilot-1) to(ship:s2)
= 240 sell plant(ship:s2) by(cash wallet:pilot-1 10000)
= 240 spend by(cash wallet:pilot-1 300) into(fee)
= 300 buy plant(ship:s2 scout) by(cash wallet:pilot-1 8000)
== answers that name only the new ship
30 read
60 spacemolt_ship/switch_ship ship=scout {"active_ship_id":"s2"}
120 spacemolt_ship/switch_ship {"active_ship_id":"s1"}
180 spacemolt_ship/switch_ship ship=scout {"active_ship_id":"s2"}
240 spacemolt_ship/switch_ship {"active_ship_id":"s3"}
300 spacemolt_ship/switch_ship ship=barge {"active_ship_id":"s4"}
= 60 open plant(ship:s2 scout ?)
= 240 open plant(ship:s3 hauler ?)
= 300 open plant(ship:s4 barge ?)
== a ship that was left is found again by its own name
60 spacemolt_ship/switch_ship {"active_ship_id":"s2","stored_ship_id":"s1"}
120 spacemolt_ship/switch_ship {"active_ship_id":"s3","stored_ship_id":"s2"}
180 spacemolt_ship/switch_ship {"active_ship_id":"s1","stored_ship_id":"s3"}
= 60 open plant(ship:s2 hauler ?)
= 120 open plant(ship:s3 hauler ?)
== what lies aboard goes to the locker when a pilot takes another ship
had 6 ore hold, 1 module hold
30 spacemolt/install_mod
  1 module hold > expense:ship_fitting
60 spacemolt_ship/switch_ship {"active_ship_id":"s2","class_id":"scout","cargo_to_storage":[{"item_id":"ore","quantity":6}]}
  6 ore hold > expense:ship_fitting
  1 module expense:ship_fitting > hold
120 read
  6 ore nobody > locker
= 30 move goods(module 1 hold:pilot-1) to(ship:pilot-1)
= 60 open plant(ship:s2 scout ?)
= 60 move goods(module 1 ship:pilot-1) to(hold:pilot-1)
= 60 move goods(ore 6 hold:pilot-1) to(locker:aurora:pilot-1)
== a module that is taken out comes back at its cost, and one that nobody saw go in was there before the books
had 1 module hold
60 spacemolt/install_mod
  1 module hold > expense:ship_fitting
120 spacemolt/uninstall_mod
  1 module expense:ship_fitting > hold
180 spacemolt/uninstall_mod
  1 module expense:ship_fitting > hold
= 60 move goods(module 1 hold:pilot-1) to(ship:pilot-1)
= 120 move goods(module 1 ship:pilot-1) to(hold:pilot-1)
= 180 open goods(module 1 hold:pilot-1 ?) basis(estimated)
== a refit brings the modules back to the locker
had 1 module hold
60 spacemolt/install_mod
  1 module hold > expense:ship_fitting
120 spacemolt_ship/refit_ship {"modules_returned":0}
180 spacemolt_ship/refit_ship {"modules_returned":1}
240 read
  1 module nobody > locker
= 60 move goods(module 1 hold:pilot-1) to(ship:pilot-1)
= 180 move goods(module 1 ship:pilot-1) to(locker:aurora:pilot-1)
== a ship that somebody sells us twice is a new one, and the last one is sold
had 90000 cr wallet
60 spacemolt_ship/buy_listed_ship ship=scout {"price":90,"seller":"vega","ship_id":"s2","class_id":"scout"}
  9000 cr wallet > expense:market_purchase
120 spacemolt_ship/buy_listed_ship ship=scout {"price":80,"seller":"vega","ship_id":"s2","class_id":"scout"}
  8000 cr wallet > expense:market_purchase
180 spacemolt_ship/sell_ship_to_order ship=scout {"ship_id":"s2"}
  10000 cr revenue:market_sale > wallet
240 read ship=barge
= 60 buy <vega> plant(ship:s2 scout) by(cash wallet:pilot-1 9000)
= 120 buy <vega> plant(ship:s2:postgres:2 scout) by(cash wallet:pilot-1 8000)
= 180 sell plant(ship:s2:postgres:2) by(cash wallet:pilot-1 10000)
= 180 open plant(ship:pilot-1:2 barge ?)
== a ship without a price or a name, and a sale that names no ship
60 spacemolt_ship/buy_listed_ship {"class_id":"scout"}
120 spacemolt_ship/sell_ship_to_order ship=scout
  10000 cr revenue:market_sale > wallet
= 60 open plant(ship:postgres:1 scout ?)
= 120 open plant(ship:postgres:2 ship ?)
= 120 sell plant(ship:postgres:2) by(cash wallet:pilot-1 10000)
== what a scrapped ship gives back, and what goes with it
had 1 module hold, 1 drill hold, 5000 cr wallet, 1 ore shelf
60 spacemolt/install_mod
  1 module hold > expense:ship_fitting
70 spacemolt/install_mod
  1 drill hold > expense:ship_fitting
80 spacemolt_salvage/insure {"premium":5}
  500 cr wallet > expense:insurance_premium
120 spacemolt_ship/switch_ship {"active_ship_id":"s2","stored_ship_id":"s1","class_id":"scout"}
180 spacemolt_ship/scrap_ship ship=scout {"scrapped_ship_id":"s1","scrapped_class":"hauler","modules_to_storage":[{"module_type":"module"}],"cargo_to_storage":[{"item_id":"ore","quantity":3},{"item_id":"scrap","quantity":1}]}
  1 ore expense:casualty_or_disposal > locker
  2 scrap expense:casualty_or_disposal > locker
  1 ore shelf > nobody
240 read
  1 module nobody > locker
  2 ore nobody > locker
= 60 move goods(module 1 hold:pilot-1) to(ship:pilot-1)
= 70 move goods(drill 1 hold:pilot-1) to(ship:pilot-1)
= 80 begin cover:postgres:3 <insurer> as(prepaid) cash(wallet:pilot-1 500) dueMs(1800604880000)
= 120 open plant(ship:s2 scout ?)
= 180 move goods(module 1 ship:pilot-1) to(locker:aurora:pilot-1)
= 180 close cover:postgres:3 into(premium)
= 180 close ship:pilot-1 into(disposal)
= 180 gain how(salvaged) goods(ore 3 locker:aurora:pilot-1, scrap 2 locker:aurora:pilot-1)
= 180 gap how(missing) goods(ore 1 aurora)
== a new cover ends the old one, and the last one ends when the ship is sold
had 5000 cr wallet
60 spacemolt_salvage/insure {"premium":5}
  500 cr wallet > expense:insurance_premium
120 spacemolt_salvage/insure {"premium":8}
  800 cr wallet > expense:insurance_premium
150 spacemolt_ship/switch_ship {"active_ship_id":"s2","stored_ship_id":"s1","class_id":"scout"}
180 spacemolt_ship/sell_ship_to_order {"ship_id":"s1"}
  10000 cr revenue:market_sale > wallet
= 60 begin cover:postgres:1 <insurer> as(prepaid) cash(wallet:pilot-1 500) dueMs(1800604860000)
= 120 close cover:postgres:1 into(premium)
= 120 begin cover:postgres:2 <insurer> as(prepaid) cash(wallet:pilot-1 800) dueMs(1800604920000)
= 150 open plant(ship:s2 scout ?)
= 180 close cover:postgres:2 into(premium)
= 180 sell plant(ship:pilot-1) by(cash wallet:pilot-1 10000)
== a cover that ran out before the loss is a cost of the job that bought it
until 200
had 500 cr wallet
60 spacemolt_salvage/insure {"premium":5}
  500 cr wallet > expense:insurance_premium
700000 ship_lost #guard
= 60 begin cover:postgres:1 <insurer> as(prepaid) cash(wallet:pilot-1 500) dueMs(1800604860000)
= 604860 close cover:postgres:1 into(premium) seen()
= 700000 #guard lose cause(casualty) plant(ship:pilot-1)
= 700000 #guard gain <reserve> plant(ship:pilot-1:2 ship) how(given)
== so is a cover that runs out in a later file, when nothing else happens
cut 2 200
had 500 cr wallet
60 spacemolt_salvage/insure {"premium":5}
  500 cr wallet > expense:insurance_premium
= 60 begin cover:postgres:1 <insurer> as(prepaid) cash(wallet:pilot-1 500) dueMs(1800604860000)
= 604860 close cover:postgres:1 into(premium) seen()
== a ship of ours is captured, and one of a stranger
60 observed
  hears ship_captured {"formerOwnerId":"vega","captorId":"raider-4"}
600 observed
  hears ship_captured {"formerOwnerId":"pilot-1","captorUsername":"","captorId":"raider-4"}
= 600 lose <raider-4> cause(capture) plant(ship:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 ship) how(given)
== a pilot blows his ship up, and the next reading shows no fuel
600 spacemolt/self_destruct
900 read
  1 ore nobody > hold
= 600 lose cause(self_destruct) plant(ship:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 hauler) how(given)
= 900 gap how(found) goods(ore 1 hold:pilot-1)
== a wreck that is named late is still the same loss an hour after it
until 2
600 ship_lost
660 observed
  hears player_died {"cause":"combat","wreckId":"w1"}
700 spacemolt/self_destruct
4500 observed
  hears player_died {"cause":"combat","wreckId":"w1"}
= 600 lose cause(casualty) plant(ship:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 hauler) how(given)
== two ships are lost, soon after each other and an hour later, and the trip ends with the first
until 2
had 9 fuel tank
60 spacemolt/travel @-
  3 fuel tank > expense:fuel_burn
600 ship_lost @-
610 observed
  hears player_died {"cause":"combat","wreckId":"w1"}
620 observed
  hears player_died {"cause":"combat","wreckId":"w2"}
4500 ship_lost
4600 spacemolt_ship/switch_ship {"active_ship_id":"s9"}
4700 spacemolt_ship/switch_ship {"active_ship_id":"s1"}
= 60 @- begin trip:postgres:1 as(run) with(ship:pilot-1)
= 60 @- use goods(fuel 3 tank:pilot-1) into(trip:postgres:1 fuel)
= 600 @- close trip:postgres:1 into(kind)
= 600 @- lose cause(casualty) plant(ship:pilot-1) goods(fuel 6 tank:pilot-1)
= 600 @- gain <reserve> plant(ship:pilot-1:2 hauler) how(given)
= 620 lose cause(combat) plant(ship:pilot-1:2)
= 620 gain <reserve> plant(ship:pilot-1:3 hauler) how(given)
= 4500 lose cause(casualty) plant(ship:pilot-1:3)
= 4500 gain <reserve> plant(ship:pilot-1:4 hauler) how(given)
= 4600 open plant(ship:s9 hauler ?)
== what left the hold in the moment of a loss does not go down
had 5 scrap hold, 4 ore hold, 1 scrap locker
600 ship_lost
  2 scrap hold > locker
  1 scrap locker > shelf
= 600 lose cause(casualty) plant(ship:pilot-1) goods(scrap 3 hold:pilot-1, ore 4 hold:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 600 move goods(scrap 2 hold:pilot-1) to(locker:aurora:pilot-1)
= 600 move goods(scrap 1 locker:aurora:pilot-1) to(aurora)
== the insurance of a pilot whom it leaves with 100 credits is no help
had 3500 cr wallet
60 spacemolt_salvage/insure {"premium":5}
  500 cr wallet > expense:insurance_premium
600 ship_lost #guard
  hears player_died {"cause":"pirate","insurancePayout":70}
  7000 cr revenue:insurance_payout > wallet
= 60 begin cover:postgres:1 <insurer> as(prepaid) cash(wallet:pilot-1 500) dueMs(1800604860000)
= 600 close cover:postgres:1 into(premium)
= 600 #guard lose <pirates> cause(pirate) plant(ship:pilot-1)
= 600 #guard gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 600 #guard collect <insurer> from(recovery:insurance) to(cash wallet:pilot-1 7000)
== a pilot who blows an insured ship up gets help, and what turns up elsewhere is no part of it
had 3500 cr wallet
60 spacemolt_salvage/insure {"premium":5}
  500 cr wallet > expense:insurance_premium
600 spacemolt/self_destruct
  7000 cr nobody > wallet
  2 ore nobody > locker
= 60 begin cover:postgres:1 <insurer> as(prepaid) cash(wallet:pilot-1 500) dueMs(1800604860000)
= 600 close cover:postgres:1 into(premium)
= 600 lose cause(self_destruct) plant(ship:pilot-1)
= 600 gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 600 collect <reserve> from(grant) to(cash wallet:pilot-1 7000)
= 600 gap how(found) goods(ore 2 locker:aurora:pilot-1)
== a drone of ours that is shot down is lost once, whoever hears of it
had 1 drone hold
60 spacemolt_drone/deploy
  1 drone hold > stock:drone_field
120 observed
  hears drone_destroyed {"droneId":"d9","ownerId":"vega","droneType":"drone","killerId":"pilot-1"}
  hears drone_destroyed {"droneId":"d1","ownerId":"pilot-1","droneType":"drone","killerId":"vega"}
180 pilot-2 observed
  hears drone_destroyed {"droneId":"d1","ownerId":"pilot-1","droneType":"drone","killerId":"vega"}
= 60 move goods(drone 1 hold:pilot-1) to(drones-out)
= 120 lose <vega> cause(combat) goods(drone 1 drones-out)
= 180 pilot-2 gain <pilot-2> how(contributed) plant(ship:pilot-2 hauler ?)
== a station that falls takes its buildings and its stores with it, and nothing else
had 1 fuel tank, 2000000 cr asset:ppe:owned_bases:aurora, 300 cr asset:ppe:facilities:aurora, 200 cr asset:ppe:facilities:borealis, 20 ore shelf, 30 fuel bunker, 90000 cr wallet
60 spacemolt_facility/build {"facility_id":"f1"}
  500 cr wallet > asset:ppe:facilities:aurora
80 spacemolt_facility/build @- {"facility_id":"f3"}
  500 cr wallet > asset:ppe:facilities:dusk
90 spacemolt_ship/buy_listed_ship {"price":90,"ship_id":"s2","class_id":"scout"}
  9000 cr wallet > expense:market_purchase
95 spacemolt_facility/job_add {"job_id":"j1","facility_id":"f1","produces":[{"item_id":"steel","quantity":2}]}
  8 ore shelf > stock:craft_wip:aurora
600 observed
  hears base_destroyed {"baseId":"aurora","attackerId":"vega"}
  hears base_destroyed {"baseId":"aurora"}
  hears base_destroyed {}
= 60 buy plant(facility:f1 facility) by(cash wallet:pilot-1 500)
= 80 @- buy plant(facility:f3 facility) by(cash wallet:pilot-1 500)
= 90 buy plant(ship:s2 scout) by(cash wallet:pilot-1 9000)
= 95 begin job:j1 as(job) goods(ore 8 aurora) makes(steel 2) with(facility:f1)
= 600 use goods(ore 8 job:j1) into(waste)
= 600 lose <vega> cause(combat) plant(facility:before:aurora, facility:f1, station:aurora) goods(ore 12 aurora, fuel 30 bunker:aurora)
= 600 close job:j1
apart job ore -8
== the fuel of a trip goes into the ore it brought
had 10 fuel tank
60 spacemolt/travel @-
  3 fuel tank > expense:fuel_burn
300 spacemolt/mine @-
  10 ore revenue:extraction_volume > hold
600 spacemolt/travel
  4 fuel tank > expense:fuel_burn
720 spacemolt_storage/deposit
  10 ore hold > shelf
= 60 @- begin trip:postgres:1 as(run) with(ship:pilot-1)
= 60 @- use goods(fuel 3 tank:pilot-1) into(trip:postgres:1 fuel)
= 300 @- gain how(mined) goods(ore 10 hold:pilot-1)
= 600 use goods(fuel 4 tank:pilot-1) into(trip:postgres:1 fuel)
= 719.999 close trip:postgres:1 into(stock ore hold:pilot-1 10)
= 720 move goods(ore 10 hold:pilot-1) to(aurora)
== what a pilot uses, throws away, fits and buys on the way ends no trip, and what stays aboard pays for no later one
had 10 fuel tank, 900 cr wallet, 1 module hold, 5 round hold
30 read
60 spacemolt/travel @-
  3 fuel tank > expense:fuel_burn
300 spacemolt/mine @-
  10 ore revenue:extraction_volume > hold
360 spacemolt/attack @-
  2 round hold > expense:combat_ammo
420 spacemolt/jettison @-
  1 ore hold > expense:casualty_or_disposal
480 spacemolt/install_mod @-
  1 module hold > expense:ship_fitting
540 spacemolt/refuel @borealis
  100 cr wallet > expense:fuel_purchase
  1 fuel revenue:purchase_volume > tank
600 spacemolt_storage/deposit
  4 ore hold > shelf
700 spacemolt/travel
  1 fuel tank > expense:fuel_burn
= 60 @- begin trip:postgres:2 as(run) with(ship:pilot-1)
= 60 @- use goods(fuel 3 tank:pilot-1) into(trip:postgres:2 fuel)
= 300 @- gain how(mined) goods(ore 10 hold:pilot-1)
= 360 @- use goods(round 2 hold:pilot-1) into(trip:postgres:2 supplies:ammo)
= 420 @- lose cause(jettison) goods(ore 1 hold:pilot-1)
= 480 @- move goods(module 1 hold:pilot-1) to(ship:pilot-1)
= 540 @borealis buy by(cash wallet:pilot-1 100) goods(fuel 1 tank:pilot-1)
= 599.999 close trip:postgres:2 into(stock ore hold:pilot-1 9)
= 600 move goods(ore 4 hold:pilot-1) to(aurora)
= 700 begin trip:postgres:9 as(run) with(ship:pilot-1)
= 700 use goods(fuel 1 tank:pilot-1) into(trip:postgres:9 fuel)
= 700 close trip:postgres:9 into(kind)
== a trip that brings nothing home is a cost of its job
had 10 fuel tank
30 read
60 spacemolt/travel @-
  3 fuel tank > expense:fuel_burn
300 spacemolt/attack @-
  7500 cr revenue:mission_or_bounty > wallet
600 spacemolt/travel
  4 fuel tank > expense:fuel_burn
= 60 @- begin trip:postgres:2 as(run) with(ship:pilot-1)
= 60 @- use goods(fuel 3 tank:pilot-1) into(trip:postgres:2 fuel)
= 300 @- earn services(bounty) by(cash wallet:pilot-1 7500)
= 600 use goods(fuel 4 tank:pilot-1) into(trip:postgres:2 fuel)
= 600 close trip:postgres:2 into(kind)
== a trip that earned by a service is over at the next station
had 10 fuel tank
30 read
60 spacemolt/travel @-
  3 fuel tank > expense:fuel_burn
300 spacemolt/attack @-
  7500 cr revenue:mission_or_bounty > wallet
600 spacemolt/travel @borealis
  4 fuel tank > expense:fuel_burn
= 60 @- begin trip:postgres:2 as(run) with(ship:pilot-1)
= 60 @- use goods(fuel 3 tank:pilot-1) into(trip:postgres:2 fuel)
= 300 @- earn services(bounty) by(cash wallet:pilot-1 7500)
= 600 @borealis use goods(fuel 4 tank:pilot-1) into(trip:postgres:2 fuel)
= 600 @borealis close trip:postgres:2 into(kind)
== the way out to fetch goods is part of what they cost, whatever of them was still aboard
had 10 fuel tank, 9000 cr wallet, 4 plate hold
30 read
60 spacemolt/travel @borealis
  3 fuel tank > expense:fuel_burn
  100 cr wallet > expense:crew_payroll
120 spacemolt/buy @borealis
  5000 cr wallet > expense:market_purchase
  10 plate revenue:purchase_volume > hold
600 spacemolt/travel
  4 fuel tank > expense:fuel_burn
630 spacemolt/buy
  1200 cr wallet > expense:market_purchase
  1 plate revenue:purchase_volume > hold
  1 plate nobody > hold
660 spacemolt_storage/deposit
  16 plate hold > shelf
= 60 @borealis begin trip:postgres:2 as(run) with(ship:pilot-1)
= 60 @borealis spend by(cash wallet:pilot-1 100) into(trip:postgres:2 labor:crew)
= 60 @borealis use goods(fuel 3 tank:pilot-1) into(trip:postgres:2 fuel)
= 120 @borealis buy by(cash wallet:pilot-1 5000) goods(plate 10 hold:pilot-1)
= 600 use goods(fuel 4 tank:pilot-1) into(trip:postgres:2 fuel)
= 630 buy by(cash wallet:pilot-1 1200) goods(plate 1 hold:pilot-1)
= 630 gap how(found) goods(plate 1 hold:pilot-1)
= 659.999 close trip:postgres:2 into(stock plate hold:pilot-1 16)
= 660 move goods(plate 16 hold:pilot-1) to(aurora)
== a trip that carried the freight of others is a cost of that job
had 10 fuel tank
60 spacemolt_shipping/accept {"shipment_id":"s1","shipper":"vega","reward":12}
  6 plate stock:carried_freight:pilot-1 > hold
300 spacemolt/travel @borealis
  3 fuel tank > expense:fuel_burn
360 spacemolt_shipping/deliver @borealis {"shipment_id":"s1"}
  6 plate hold > stock:carried_freight:pilot-1
  1200 cr revenue:mission_or_bounty > wallet
= 60 begin carried:s1 <vega> as(custody) goods(plate 6) promised(1200)
= 300 @borealis begin trip:postgres:2 as(run) with(ship:pilot-1)
= 300 @borealis use goods(fuel 3 tank:pilot-1) into(trip:postgres:2 fuel)
= 360 @borealis move goods(plate 6 carried:s1)
= 360 @borealis earn <vega> services(freight) by(cash wallet:pilot-1 1200)
= 360 @borealis close trip:postgres:2 into(kind)
= 360 @borealis close carried:s1
== cargo that changes its order takes the cost of its trip along
had 10 fuel tank
30 read #dig
60 spacemolt/travel @- #dig
  3 fuel tank > expense:fuel_burn
300 spacemolt/mine @- #dig
  10 ore revenue:extraction_volume > hold
400 cycle_marked @- #dig
600 assigned @- #sell
900 spacemolt/travel @borealis #sell
  2 fuel tank > expense:fuel_burn
960 spacemolt/sell @borealis #sell
  5000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
= 60 @- #dig begin trip:postgres:2 as(run) with(ship:pilot-1)
= 60 @- #dig use goods(fuel 3 tank:pilot-1) into(trip:postgres:2 fuel)
= 300 @- #dig gain how(mined) goods(ore 10 hold:pilot-1)
= 599.999 @- #dig close trip:postgres:2 into(stock ore hold:pilot-1 10)
= 900 @borealis #sell begin trip:postgres:6 as(run) with(ship:pilot-1)
= 900 @borealis #sell use goods(fuel 2 tank:pilot-1) into(trip:postgres:6 fuel)
= 959.999 @borealis #sell close trip:postgres:6 into(stock ore hold:pilot-1 10)
= 960 @borealis #sell sell goods(ore 10 hold:pilot-1) by(cash wallet:pilot-1 5000)
== a trip with goods that nobody unloads ends with its second round
had 9 fuel tank, 4 round hold
60 spacemolt/travel @-
  3 fuel tank > expense:fuel_burn
120 cycle_marked @-
180 cycle_marked @-
= 60 @- begin trip:postgres:1 as(run) with(ship:pilot-1)
= 60 @- use goods(fuel 3 tank:pilot-1) into(trip:postgres:1 fuel)
= 180 @- close trip:postgres:1 into(kind)
== an open trip ends with the round, with the order, and when a pilot without an order gets one
had 40 fuel tank
30 read #dig
60 spacemolt/travel @- #dig
  3 fuel tank > expense:fuel_burn
90 read @- #-
120 cycle_marked @- #dig
180 spacemolt/travel @- #dig
  4 fuel tank > expense:fuel_burn
240 released @- #dig
300 spacemolt/travel @- #-
  5 fuel tank > expense:fuel_burn
360 assigned @- #sell
420 spacemolt/travel @- #sell
  2 fuel tank > expense:fuel_burn
480 spacemolt/travel #-
  1 fuel tank > expense:fuel_burn
= 60 @- #dig begin trip:postgres:2 as(run) with(ship:pilot-1)
= 60 @- #dig use goods(fuel 3 tank:pilot-1) into(trip:postgres:2 fuel)
= 120 @- #dig close trip:postgres:2 into(kind)
= 180 @- #dig begin trip:postgres:5 as(run) with(ship:pilot-1)
= 180 @- #dig use goods(fuel 4 tank:pilot-1) into(trip:postgres:5 fuel)
= 240 @- #dig close trip:postgres:5 into(kind)
= 300 @- #- begin trip:postgres:7 as(run) with(ship:pilot-1)
= 300 @- #- use goods(fuel 5 tank:pilot-1) into(trip:postgres:7 fuel)
= 360 @- #- close trip:postgres:7 into(kind)
= 420 @- #sell begin trip:postgres:9 as(run) with(ship:pilot-1)
= 420 @- #sell use goods(fuel 2 tank:pilot-1) into(trip:postgres:9 fuel)
= 480 #- use goods(fuel 1 tank:pilot-1) into(trip:postgres:9 fuel)
= 480 #sell close trip:postgres:9 into(kind)
== old goods count at what they would bring at their station, block by block, else at what it takes to buy them, and our own offers are no price
book aurora 0 {"bids":[{"itemId":"ore","priceCenti":300,"qty":10},{"itemId":"ore","priceCenti":200,"qty":5},{"itemId":"slag","priceCenti":900,"qty":9,"ownerTag":"LANTERN"},{"itemId":"slag","priceCenti":800,"qty":9,"source":"pilot-2"},{"itemId":"slag","priceCenti":300,"qty":9}],"asks":[{"itemId":"ore","priceCenti":400,"qty":99},{"itemId":"plate","priceCenti":0,"qty":1},{"itemId":"plate","priceCenti":400,"qty":1}]}
had 20 ore shelf, 3 plate shelf, 2 relic shelf, 2 slag shelf, 5000 cr treasury
^ -0.001 open balances(cash treasury 5000)
^ -0.001 open goods(ore 20 aurora 5000, slag 2 aurora 600, plate 3 aurora 1200, relic 2 aurora ?) basis(estimated)
== old goods aboard a ship count at the lowest bid anywhere
book aurora 0 {"bids":[{"itemId":"ore","priceCenti":300,"qty":10}],"asks":[]}
book borealis 0 {"bids":[{"itemId":"ore","priceCenti":250,"qty":10}],"asks":[]}
had 4 ore hold
^ -0.001 open plant(ship:pilot-1 ship ?)
^ -0.001 open goods(ore 4 hold:pilot-1 1000) basis(estimated)
== old goods count at what others paid in this file, less a fifth
book aurora 0 {"bids":[{"itemId":"ore","priceCenti":300,"qty":9}]}
had 5 ore shelf, 10 ore hold
60 spacemolt/sell
  4000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
^ -0.001 open plant(ship:pilot-1 hauler ?)
^ -0.001 open goods(ore 5 aurora 1600) basis(estimated)
^ -0.001 open goods(ore 10 hold:pilot-1 3200) basis(estimated)
= 60 sell goods(ore 10 hold:pilot-1) by(cash wallet:pilot-1 4000)
== a place that ecdysis opens below zero opens empty, and what comes later fills it
had -5 ore hold
60 read
  8 ore nobody > hold
= 60 gap how(found) goods(ore 3 hold:pilot-1)
? -0.001 hold:pilot-1 nobody: ecdysis opens this place below zero: 5 ore
== the first reading of our own shelf shows what was there before, but not less, and nothing that comes later
had 4 water shelf
shelf 300 aurora faction_storage faction {"ore":7,"water":3}
shelf 300 aurora faction_storage faction:vega {"ore":70}
shelf 300 aurora station_storage station {"ore":80}
60 spacemolt_storage/withdraw
  2 ore shelf > hold
300 read
  in station-storage:aurora:postgres:N
  1 ore nobody > shelf
600 spacemolt_storage/deposit
  1 ore hold > shelf
apart aurora ore 8
^ -0.001 open plant(ship:pilot-1 hauler ?)
^ -0.001 open goods(ore 8 aurora ?, water 4 aurora ?) basis(estimated)
= 60 move goods(ore 2 aurora) to(hold:pilot-1)
= 300 gap how(found) goods(ore 1 aurora) seen(postgres:2, 300)
= 300 @- #- nobody count goods(ore 7 aurora, water 3 aurora)
= 600 move goods(ore 1 hold:pilot-1) to(aurora)
== goods of others at the start are aboard with those who carry them
had 7 plate hold, 4 ore hold, 9 plate hold:pilot-2, 2 ore hold:pilot-2, -5 plate stock:carried_freight:pilot-1, -6 plate stock:carried_freight:pilot-2, -7 ore stock:carried_freight
had -2 water stock:carried_freight:pilot-2
60 nobody read
^ -0.001 pilot-1 begin carried:before:pilot-1 as(custody) goods(ore 4, plate 5)
^ -0.001 pilot-2 begin carried:before:pilot-2 as(custody) goods(ore 2, plate 6)
^ -0.001 open plant(ship:pilot-1 ship ?, ship:pilot-2 ship ?)
^ -0.001 open goods(plate 2 hold:pilot-1 ?) basis(estimated)
^ -0.001 open goods(plate 3 hold:pilot-2 ?) basis(estimated)
? -0.001 hold:pilot-2 nobody: goods of others are gone, and nobody says what we owe for them: 2 water
? -0.001 elsewhere nobody: goods of others are gone, and nobody says what we owe for them: 1 ore
== what a station and a plant cost before the books
had 500 cr asset:ppe:bases, 300 cr asset:ppe:facilities:aurora, 200 cr asset:ppe:facilities:borealis, 2 water asset:ppe_materials:bases
60 nobody read
^ -0.001 open plant(station:before station 500)
^ -0.001 open plant(facility:before:aurora facility 300)
^ -0.001 open plant(facility:before:borealis facility 200)
? -0.001 station:before nobody: this went into a building before the books, and nobody knows its cost: 2 water
== what waited in offers, parcels and missions before the books
had 100 cr bids, 200 cr asset:escrow:faction, 300 cr asset:shipping_escrow, 400 cr asset:faction_mission_escrow, 500 cr asset:ship_commission, 600 cr asset:tax_prepayment, 1 ore asks
had 2 ore stock:faction_market_escrow:aurora, 3 ore stock:shipping_transit:aurora, 4 ore stock:faction_mission_escrow, -5 scrap stock:gift_transit:aurora
apart gift scrap 5
60 nobody read
^ -0.001 open plant(ship:pilot-1 ship ?)
^ -0.001 open balances(cash treasury 1400)
^ -0.001 open balances(advance:tax tax-ahead empire 600)
^ -0.001 open balances(cash wallet:pilot-1 100)
^ -0.001 open goods(ore 2 aurora ?) basis(estimated)
^ -0.001 open goods(ore 7 elsewhere ?) basis(estimated)
^ -0.001 open goods(ore 1 locker:aurora:pilot-1 ?) basis(estimated)
^ -0.001 begin bids:faction as(bid) cash(treasury 200)
^ -0.001 begin bids:pilot-1 as(bid) cash(wallet:pilot-1 100)
^ -0.001 begin mission:before as(reserve) goods(ore 4 elsewhere) cash(treasury 400)
^ -0.001 begin commission:before as(build) cash(treasury 500)
^ -0.001 begin shipment:before as(parcel) goods(ore 3 elsewhere) cash(treasury 300)
^ -0.001 begin asks:aurora:faction as(ask) goods(ore 2 aurora)
^ -0.001 begin asks:aurora:pilot-1 as(ask) goods(ore 1 locker:aurora:pilot-1)
== a gift on its way when the books begin
had 5 ore stock:gift_transit:aurora, 700 cr asset:transfer_control_out:fleet, 1 fuel tank:pilot-2
60 pilot-2 observed
  5 ore stock:gift_transit:aurora > locker
  700 cr asset:transfer_control_in:fleet > wallet
^ -0.001 open plant(ship:pilot-2 hauler ?)
^ -0.001 open goods(fuel 1 tank:pilot-2 ?) basis(estimated)
= 60 pilot-2 gap how(found) goods(ore 5 locker:aurora:pilot-2) cash(wallet:pilot-2 700)
? -0.001 elsewhere nobody: this was on its way between our pilots before the books, and nobody says where it is: 700
? -0.001 elsewhere nobody: this was on its way between our pilots before the books, and nobody says where it is: 5 ore
== the game counts the treasury, and what comes later is not in it
cut 1 2
had 1000 cr treasury
treasury 120
60 spacemolt_faction/prepay_tax
  200 cr treasury > asset:faction_tax_prepaid
180 spacemolt_faction/prepay_tax
  100 cr treasury > asset:faction_tax_prepaid
= 60 pay from(cash treasury 200) to(advance:tax tax-ahead empire 200)
= 120 @- #- nobody count cash(800 treasury)
= 180 pay from(cash treasury 100) to(advance:tax tax-ahead empire 100)
== a count of the treasury belongs to the file in whose time it was made
cut 1 2
had 1000 cr treasury
treasury 3700
60 spacemolt_faction/prepay_tax
  200 cr treasury > asset:faction_tax_prepaid
3800 spacemolt_faction/prepay_tax
  100 cr treasury > asset:faction_tax_prepaid
= 60 pay from(cash treasury 200) to(advance:tax tax-ahead empire 200)
= 3700 @- #- nobody count cash(800 treasury)
= 3800 pay from(cash treasury 100) to(advance:tax tax-ahead empire 100)
== goods that ecdysis opens later without a pilot were there at the start
had 1 fuel tank
600 nobody read
  5 ore before > shelf
^ -0.001 open plant(ship:pilot-1 ship ?)
^ -0.001 open goods(ore 5 aurora ?) basis(estimated)
^ -0.001 open goods(fuel 1 tank:pilot-1 ?) basis(estimated)
== the second reading of a shelf is a count, in the next file too
cut 1 2
had 1 fuel tank
shelf 300 aurora faction_storage faction {"ore":7}
shelf 3900 aurora faction_storage faction {"ore":9}
shelf 4000 borealis faction_storage faction {"ore":3}
apart borealis ore 3
apart aurora ore 7
^ -0.001 open plant(ship:pilot-1 ship ?)
^ -0.001 open goods(fuel 1 tank:pilot-1 ?) basis(estimated)
^ -0.001 open goods(ore 7 aurora ?) basis(estimated)
^ 3599.999 open goods(ore 3 borealis ?) basis(estimated)
= 300 @- #- nobody count goods(ore 7 aurora)
= 3900 @- #- nobody count goods(ore 9 aurora)
= 4000 @- #- nobody count goods(ore 3 borealis)
== the hours of a pilot of whom nothing else is known, but none from before the books
had 1 fuel tank
60 nobody read
hour -1 pilot-1 trade 3600 3600
row rollup_base_hourly {"bucket_start_ms":1799996400000,"base_id":"aurora","rent_centi":500,"tourism_delta_centi":0}
hour 0 pilot-1 trade 3600 3600
= 3599.999 @- work ship:pilot-1 time(work 3600000)
== goods that nobody saw come are found a moment before they leave
had 1 fuel tank
60 spacemolt_storage/deposit
  5 ore hold > shelf
120 spacemolt/mine @-
  2 ore revenue:extraction_volume > hold
180 spacemolt_storage/deposit
  2 ore hold > shelf
= 60 move goods(ore 5 hold:pilot-1) to(aurora)
= 59.999 gap how(found) goods(ore 5 hold:pilot-1)
= 120 @- gain how(mined) goods(ore 2 hold:pilot-1)
= 180 move goods(ore 2 hold:pilot-1) to(aurora)
== what a reading misses is never more than what is there
had 5 ore hold
60 read
  4 ore hold > nobody
  4 ore hold > expense:unclassified_volume
  2 water hold > nobody
90 read
  1 water hold > nobody
apart hold:pilot-1 ore 3
apart hold:pilot-1 water 3
= 60 gap how(missing) goods(ore 5 hold:pilot-1)
== a reading that is older than a trade counts everything
had 10 ore hold, 5000 cr wallet:pilot-2
60 pilot-2 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-1"}]}
  2000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
65 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
look 59 pilot-1 {"credits":0,"fuel":0,"cargo":{"ore":10}}
look 65 pilot-2 {"credits":3000,"fuel":0,"cargo":{"ore":10}}
= 59 @- #- count goods(ore 10 hold:pilot-1, fuel 0 tank:pilot-1) cash(0 wallet:pilot-1)
= 60 pilot-2 move cash(wallet:pilot-2 2000) to(wallet:pilot-1) seen(postgres:1, postgres:2, 65)
= 60 pilot-2 move goods(ore 10 hold:pilot-1) to(hold:pilot-2) seen(postgres:1, postgres:2, 65)
= 65 @- #- pilot-2 count goods(ore 10 hold:pilot-2, fuel 0 tank:pilot-2) cash(3000 wallet:pilot-2)
== a reading beside the second half of a trade counts everything
had 10 ore hold, 5000 cr wallet:pilot-2
60 pilot-2 spacemolt/buy {"item_id":"ore","quantity":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-1"}]}
  2000 cr wallet > expense:market_purchase
  10 ore revenue:purchase_volume > hold
65 spacemolt/sell {"item_id":"ore","quantity_sold":10,"fills":[{"quantity":10,"price_each":2,"counterparty":"pilot-2"}]}
  2000 cr revenue:market_sale > wallet
  10 ore hold > expense:cogs_volume
look 65 pilot-1 {"credits":2000,"fuel":0,"cargo":{}}
= 60 pilot-2 move cash(wallet:pilot-2 2000) to(wallet:pilot-1) seen(postgres:1, postgres:2, 65)
= 60 pilot-2 move goods(ore 10 hold:pilot-1) to(hold:pilot-2) seen(postgres:1, postgres:2, 65)
= 65 @- #- count goods(fuel 0 tank:pilot-1) cash(2000 wallet:pilot-1)
== a reading corrects the books, and what it found is there to be moved
had 5 ore hold, 500 cr wallet
look 60 pilot-1 {"credits":400,"fuel":3,"cargo":{"ore":7}}
120 spacemolt_storage/deposit
  7 ore hold > shelf
= 60 @- #- count goods(ore 7 hold:pilot-1, fuel 3 tank:pilot-1) cash(400 wallet:pilot-1)
= 120 move goods(ore 7 hold:pilot-1) to(aurora)
== a count ends the wait for a reading
had 9000 cr wallet
60 spacemolt/create_buy_order {"order_id":"o1","item_id":"ore","quantity":10,"price_each":5}
  5000 cr wallet > bids
120 observed
  hears exchange_fill {"side":"buy","orderId":"o1","itemId":"ore","quantity":4,"priceEach":5,"counterpartyPilotId":"vega"}
  2000 cr bids > expense:market_purchase
shelf 300 aurora personal_storage pilot-1 {"ore":0}
600 read
  4 ore nobody > locker
apart locker:aurora:pilot-1 ore 4
= 60 begin bids:pilot-1 as(bid) cash(wallet:pilot-1 5000)
= 120 buy <vega> by(escrow bids:pilot-1 2000) goods(ore 4 locker:aurora:pilot-1)
= 300 @- #- nobody count goods(ore 0 locker:aurora:pilot-1)
= 600 gap how(found) goods(ore 4 locker:aurora:pilot-1)
== a pilot who comes later brings a ship, credits and goods
had 1 fuel tank
600 pilot-2 observed
  3000 cr before > wallet
  4 ore before > hold
= 600 pilot-2 gain <pilot-2> how(contributed) plant(ship:pilot-2 hauler ?)
= 600 pilot-2 collect <pilot-2> from(contributed) to(cash wallet:pilot-2 3000)
= 600 pilot-2 gain <pilot-2> how(contributed) goods(ore 4 hold:pilot-2 ?) basis(estimated)
== rows that have left the database are a question
had 1000 cr wallet
hidden 300 cr nobody > wallet
^ -0.001 open plant(ship:pilot-1 ship ?)
^ -0.001 open balances(cash wallet:pilot-1 1300)
? -0.001 wallet:pilot-1 nobody: the balances of ecdysis changed, and the rows that say why have left the database: 300
== the hours of an order go to the ship that flew them
had 1 fuel tank
30 read
hour 0 pilot-1 trade 3600 3000 {"tokens":500,"usd":70}
= 3599.999 @- work ship:pilot-1 time(work 3000000, offline 600000) spent(tokens 500, micro_usd 70)
== an hour with two ships is shared by time
had 100 cr wallet
0 read
900 ship_lost
hour 0 pilot-1 trade 3600 3600
= 900 lose cause(casualty) plant(ship:pilot-1)
= 900 gain <reserve> plant(ship:pilot-1:2 ship) how(given)
= 899.999 @- work ship:pilot-1 time(work 900000)
= 3599.999 @- work ship:pilot-1:2 time(work 2700000)
== an hour with three orders gives each ship the time it served each, and the first of them what the order spent
had 100 cr wallet
0 read
1200 assigned #sell
1800 ship_lost #sell
2400 assigned #guard
hour 0 pilot-1 trade 1200 1200 {"tokens":7}
hour 0 pilot-1 sell 1200 600 {"tokens":8}
hour 0 pilot-1 guard 1200 1200 {"tokens":9}
= 1800 #sell lose cause(casualty) plant(ship:pilot-1)
= 1800 #sell gain <reserve> plant(ship:pilot-1:2 hauler) how(given)
= 3599.999 @- #guard work ship:pilot-1:2 time(work 1200000) spent(tokens 9)
= 1799.999 @- #sell work ship:pilot-1 time(work 300000, offline 300000) spent(tokens 8)
= 3599.999 @- #sell work ship:pilot-1:2 time(work 300000, offline 300000)
= 1799.999 @- work ship:pilot-1 time(work 1200000) spent(tokens 7)
== rounds and fights are counted
had 1 fuel tank
30 read
row order_cycles {"cycle_id":"c1","order_id":"trade","pilot_id":"pilot-1","ended_at_ms":1800000900000}
row combat_conflicts {"conflict_id":"fight:aurora:pilot-1","status":"ended","outcome":"fled","system_id":"dawn","last_event_at_ms":1800001200000,"enemy_kills":2,"ships_captured":1}
row combat_conflicts {"conflict_id":"fight:pilot-1:dusk","status":"open","outcome":"","system_id":"dusk","last_event_at_ms":1800001300000,"enemy_kills":0,"ships_captured":0}
= 900 @- achieve results(cycles 1)
= 1200 @dawn achieve results(fights-escaped 1, ships-destroyed 2, ships-taken 1)
== rent that ecdysis reckons and a debt that the game names are questions
had 1 fuel tank
60 observed
  hears facility_rent_warning {"baseId":"aurora","creditsOwed":7}
120 observed
  hears facility_rent_warning {"baseId":"aurora","creditsOwed":12.505}
row rollup_base_hourly {"bucket_start_ms":1800000000000,"base_id":"aurora","rent_centi":407,"tourism_delta_centi":5500}
? 0 aurora nobody: credits of guests that ecdysis reckons here, and no record says where they went: 5500
? 120 aurora: the game says that we owe rent here: 1251
? 0 aurora nobody: rent that ecdysis reckons here, and no record says who paid it: 407
== rent of an hour that two files hold is asked once, with what the second adds
cut 1 2
had 1 fuel tank
row rollup_base_hourly {"bucket_start_ms":1800000000000,"base_id":"aurora","rent_centi":407,"tourism_delta_centi":0}
row rollup_base_hourly {"bucket_start_ms":1800000000000,"base_id":"aurora","rent_centi":500,"tourism_delta_centi":0}
? 0 aurora nobody: rent that ecdysis reckons here, and no record says who paid it: 500
== an hour that ecdysis completes in the next file gives the rest there
cut 1 2
had 1 fuel tank
60 nobody read
hour 0 pilot-1 trade 1800 1800
hour 0 pilot-1 trade 3600 3000 {"tokens":70}
= 3599.999 @- work ship:pilot-1 time(work 1800000)
= 3600 @- work ship:pilot-1 time(work 1200000, offline 600000) spent(tokens 70)
== an offer of one file is sold in the next
cut 1 2
had 10 ore hold
60 spacemolt/create_sell_order {"order_id":"o1","item_id":"ore","quantity":10,"price_each":5}
  10 ore hold > asks
3700 observed
  hears exchange_fill {"side":"sell","orderId":"o1","itemId":"ore","quantity":4,"priceEach":5,"counterpartyPilotId":"vega"}
  2000 cr revenue:market_sale > wallet
  4 ore asks > expense:cogs_volume
= 60 begin asks:aurora:pilot-1 as(ask) goods(ore 10 hold:pilot-1)
= 3700 sell <vega> goods(ore 4 asks:aurora:pilot-1) by(cash wallet:pilot-1 2000)
== balances that changed between two files are a gap and a question
cut 1 2
had 1000 cr wallet, 10 ore hold
between 300 cr nobody > wallet
between 4 ore hold > nobody
^ -0.001 open plant(ship:pilot-1 ship ?)
^ -0.001 open balances(cash wallet:pilot-1 1000)
^ -0.001 open goods(ore 10 hold:pilot-1 ?) basis(estimated)
^ 3599.999 gap how(found) cash(wallet:pilot-1 300)
^ 3599.999 gap how(missing) goods(ore 4 hold:pilot-1)
? 3599.999 wallet:pilot-1 nobody: the balances of ecdysis changed between two files: 300
? 3599.999 hold:pilot-1 nobody: the balances of ecdysis changed between two files: 4 ore
== an answer that comes with the next file settles what was set aside, not what vanishes after it
cut 1 2
had 5000 cr wallet
60 lost spacemolt/buy req=r1
90 read
  1200 cr wallet > nobody
3700 late spacemolt/buy req=r1 {"fills":[{"quantity":1,"price_each":12,"counterparty":"kestrel"}],"item_id":"module","quantity":1,"total_cost":12}
  1 module revenue:purchase_volume > hold
  in postgres:N|suspense:postgres:2:0
  1200 cr nobody > expense:market_purchase ~postgres:2:0
3800 read
  1200 cr wallet > nobody
= 90 begin lost:postgres:1:wallet:pilot-1 as(unresolved) cash(wallet:pilot-1 1200)
= 3700 buy <kestrel> by(cash wallet:pilot-1 1200) goods(module 1 hold:pilot-1)
= 3700 move cash(wallet:pilot-1 lost:postgres:1:wallet:pilot-1 1200) to(wallet:pilot-1)
= 3700 close lost:postgres:1:wallet:pilot-1
= 3800 gap how(missing) cash(wallet:pilot-1 1200)
== a sale that a later file explains takes back what was found
cut 1 2
had 10 ore hold
90 read
  1500 cr nobody > wallet
3700 late spacemolt/sell req=r1
  in postgres:N|suspense:postgres:1:0
  1500 cr revenue:market_sale > nobody ~postgres:1:0
  5 ore hold > expense:cogs_volume
= 90 gap how(found) cash(wallet:pilot-1 1500)
= 3700 sell goods(ore 5 hold:pilot-1) by(cash wallet:pilot-1 1500)
= 3700 gap how(missing) cash(wallet:pilot-1 1500)
== a building that grows without a reason is a question, and so is an account that we do not know
had 1 cr treasury
60 nobody read
  700 cr nobody > asset:ppe:owned_bases:aurora
120 nobody read
  500 cr revenue:mission_or_bounty > asset:ppe:owned_bases:aurora
  600 cr asset:piggy_bank > treasury
= 120 nobody gap how(found) cash(treasury 600)
? 60 station:aurora nobody: ecdysis moved this without saying where from or where to: 700
? 120 station:aurora nobody: a debt or a building changed, and nobody says why: 500
? -0.001 asset:piggy_bank nobody: ecdysis uses an account that this program does not know: 0
== a drone that nobody saw leave is a question
had 1 fuel tank
120 observed
  hears drone_destroyed {"droneId":"d1","ownerId":"pilot-1","droneType":"drone","killerId":"vega"}
? 120 drones-out: a drone was lost, and nobody saw where it came from: 1 drone
"""
