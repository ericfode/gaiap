{
  const { G } = globalThis
  const { gaiap, cr, amount, count, word, capital } = G

  const sale = (eventId, effective, heard, units, seller) => ({
    seller, key: { source: 'till', epoch: 1, eventId }, effective, observed: heard, admitted: heard, event: { service: { units, collected: units * 1500 } },
  })
  const journal = gaiap.admitAll([sale('a1', 3, 3, 2, 'Aurora'), sale('b1', 8, 14, 4, 'Borealis')])
  const late = journal[1]
  const forged = sale('x1', 6, 5, 1, 'Somebody')
  const refusal = gaiap.admit(journal, forged).refused
  const opening = gaiap.run(gaiap.books(), [{ capital: { amount: 20000 } }, { buy: { units: 10, landed: 10000 } }])
  const taken = entry => entry.event.service.collected

  const report = (ends, close) => {
    const cut = { economic: Math.round(ends), knowledge: Math.round(close) }
    return { ...cut, sales: gaiap.visible(journal, cut), total: gaiap.close(opening, journal, cut).revenue }
  }
  const live = s => report(s.ends, s.close)
  const issued = s => s.issued.map(text => report(...text.split(' ')))
  const out = s => s.issued.includes(`${live(s).economic} ${live(s).knowledge}`)
  const unheard = r => late.effective <= r.economic && late.admitted > r.knowledge
  const outdated = (s, r) => issued(s).find(old => old.economic === r.economic && old.knowledge < r.knowledge && old.total !== r.total)

  const last = 16.8, low = 3, high = 16, most = 3, widest = G.sum(journal, taken)
  const plan = v => {
    const tight = v.w < 1000, top = tight ? 54 : 38, step = 25, first = tight ? 1.7 : 2.2
    const from = tight ? 58 : 196, to = Math.round(from + (tight ? G.clamp(v.w * 0.29, 98, 250) : v.w * 0.27))
    const knob = to + (tight ? 30 : 178), strip = knob + (tight ? 21 : 30)
    const words = v.narrow ? 58 : tight ? 150 : v.w * 0.2, room = to - from - 56, corner = G.snap(room / 5 + 6, step / 2)
    const turn = rise => tight ? Math.min(rise / 2, corner) : rise <= room ? rise / 2 : Math.min(room, rise - 60) / 2
    return { tight, narrow: v.narrow, step, from, to, knob, strip, turn, lane: tight ? room / 9 + 3 : step / 2, right: v.w, unit: (v.w - strip - words) / widest, Y: t => top + (last - t) * step, high: top + (last - first) * step }
  }

  const climb = (at, happened, heard, lane) => {
    const a = [at.from, at.Y(happened)], b = [at.to, at.Y(heard)], x = (at.from + at.to) / 2 + lane
    const rise = Math.abs(a[1] - b[1]), way = Math.sign(b[1] - a[1]), half = at.turn(rise)
    const middle = rise > half * 2 ? [[x, a[1] + way * half], [x, b[1] - way * half]] : []
    return rise < 1 ? [a, b] : [a, [x - half, a[1]], ...middle, [x + half, b[1]], b]
  }
  const edge = (at, ends, close) => climb(at, ends + 0.5, close + 0.5, -at.lane)
  const ride = (at, entry) => climb(at, entry.effective, entry.admitted, at.lane)

  const pin = (x, y, tick, tone) => [G.dot(x, y, 14, { line: tone, size: 4 }), G.text(x, y + 0.5, String(tick), { size: 14, weight: 800, at: 'middle', mid: true, tone })]
  const pins = (at, entry, tone) => [pin(at.from, at.Y(entry.effective), entry.effective, tone), pin(at.to, at.Y(entry.admitted), entry.admitted, tone)]
  const clear = (line, tick) => G.clamp(Math.abs(line + 0.5 - tick) * 5 - 1.5, 0, 1)

  const track = (at, now, entry) => G.track(ride(at, entry), { size: 9, style: now.sales.includes(entry) ? 'open' : entry.effective > now.economic ? 'planned' : 'hidden' })
  const ends = (at, s, entry) => {
    const now = live(s), y = at.Y(entry.effective), tone = now.sales.includes(entry) ? 'ink' : 'soft', value = cr(taken(entry)), whole = `${entry.seller} sells ${value}`
    return [
      pins(at, entry, tone),
      at.tight ? entry.effective <= now.economic && G.text(at.from + 20, y + 21, [whole, value], { size: 14, weight: 700, tone, halo: 'zone', room: at.to - at.from - 40 })
        : G.text(at.from - 24, y, whole, { weight: 600, tone, at: 'end', mid: true, fade: clear(s.ends, entry.effective) }),
    ]
  }

  const row = (at, y, r, note, aboard = () => 1) => {
    const parts = journal.filter(entry => aboard(entry) < 1 ? aboard(entry) > 0 : r.sales.includes(entry))
    const { body, end } = G.strip(at.strip, y - at.step / 2 + 1.5, at.unit, at.step - 3, parts.map(entry => ({ value: taken(entry) * aboard(entry), label: amount(taken(entry)), tone: 'trade' })), { size: 14, pad: 3 })
    const total = cr(r.total), size = at.tight ? 16 : 19, x = end + 8 + G.width(total, size, 800) + (at.tight ? 7 : 16)
    return [body, G.text(end + 8, y, total, { size, weight: 800, mid: true }), G.text(x, y, note, { size: at.tight ? 14 : 15, weight: 600, tone: 'soft', mid: true, room: at.right - x })]
  }

  const slots = s => issued(s).reduce((all, r) => {
    let slot = r.knowledge
    while (all.some(other => other.slot === slot) || (slot === live(s).knowledge && !out(s))) slot--
    return [...all, { r, slot }]
  }, [])
  const open = (s, tick) => ![...slots(s).map(({ slot }) => slot), ...out(s) ? [] : [s.close]].some(other => Math.abs(other - tick - 1) < 1)
  const past = (at, s, { r, slot }) => {
    const y = at.Y(r.knowledge + 0.5), shelf = at.Y(slot + 0.5), stamp = outdated(s, r) ? 'restated' : 'issued', note = `${stamp} on tick ${r.knowledge}`, above = at.narrow && open(s, slot)
    return [
      G.shape(G.path([[0, at.Y(r.economic + 0.5)], ...edge(at, r.economic, r.knowledge), ...G.route([at.to + 4, y], [at.strip, shelf])]).d, { line: 'ink', size: 2 }),
      above && G.text(at.strip, shelf - 18, [capital(note), capital(stamp)], { size: 14, weight: 700, tone: 'soft', room: at.right - at.strip }),
      row(at, shelf, r, above ? [] : [unheard(r) ? `${note}, before the receipt` : null, note, stamp]),
    ]
  }

  const beside = (tick, clock, reach) => journal.some(entry => entry[clock] > tick && entry[clock] <= tick + reach)
  const names = (at, s) => {
    const now = live(s), left = at.Y(s.ends + 0.5), right = at.Y(s.close + 0.5), look = { size: 14, weight: 700, tone: 'soft', halo: true }
    const wait = late.admitted - late.effective, crowded = [s.close, ...slots(s).map(({ slot }) => slot)].some(tick => Math.abs(tick + 0.5 - late.admitted) < 1)
    const full = left < 104 || beside(now.economic, 'effective', 3) || issued(s).some(r => r.economic === now.economic + 1)
    if (at.tight) return s.early < 0.5 && [
      G.text(1, left + (full ? 34 : -55), `Period\nends,\ntick ${now.economic}`, look),
      !out(s) && open(s, s.close) && G.text(at.strip, right - 18, [`Books close, tick ${now.knowledge}`, `Close, tick ${now.knowledge}`], { ...look, room: at.right - at.strip }),
    ]
    return [
      G.text(46, left + (beside(now.economic, 'effective', 1) ? 20 : -10), [`Period ends, tick ${now.economic}`, 'Period ends'], { ...look, room: at.from - 64 }),
      G.text(at.to + 24, right + (beside(now.knowledge, 'admitted', 1) ? 20 : -10), [`Books close, tick ${now.knowledge}`, 'Books close'], { ...look, room: at.knob - at.to - 42 }),
      G.text(at.to + 24, at.Y(late.admitted), [`the receipt, ${word(wait)} ticks later`, 'the receipt'], { mid: true, weight: 600, tone: now.sales.includes(late) ? 'ink' : 'soft', fade: clear(s.close, late.admitted), room: crowded ? at.knob - at.to - 42 : at.right }),
    ]
  }

  const story = s => {
    const now = live(s), old = outdated(s, now), age = now.knowledge - late.effective
    if (s.early) return `This sale would happen on tick ${forged.effective} and be in the books on tick ${forged.admitted}. Nobody can hear of a thing before it happens, so the books refuse it.`
    if (now.economic < late.effective) return `This report stops at tick ${now.economic}. The sale of tick ${late.effective} belongs to a later period, whenever its receipt arrives.`
    if (!old) return unheard(now)
      ? `On tick ${now.knowledge} the sale from Borealis is ${age ? `${count(age, 'tick')} old` : 'brand new'} and its receipt is still on the way. A report closed here says ${cr(now.total)}.`
      : `The books closed after the receipt came in, so this report has the sale from Borealis. It says ${cr(now.total)}.`
    return out(s)
      ? `The first report still says ${cr(old.total)} and this one says ${cr(now.total)}. Both cover the same ${word(now.economic)} ticks, and neither is ever edited.`
      : `Borealis sold ${cr(taken(late))} on tick ${late.effective}, and the receipt came on tick ${late.admitted}. The report issued on tick ${old.knowledge} did not know, and it still says ${cr(old.total)}.`
  }

  const verdict = s => {
    if (s.early) return { state: 'refused', word: 'Refused', note: `${refusal}.` }
    const now = live(s), old = outdated(s, now)
    if (old) return { state: 'holds', word: out(s) ? 'Restated' : 'Heard too late', figure: cr(now.total - old.total, { sign: true }), note: out(s) ? `The report of tick ${old.knowledge} stays beside it.` : `The report of tick ${old.knowledge} did not know.` }
    if (unheard(now)) return { state: 'unknown', word: 'Not heard yet', figure: cr(taken(late)), note: `It happened on tick ${late.effective}. The receipt comes on tick ${late.admitted}.` }
    return { state: 'holds', word: 'All heard', figure: cr(now.total), note: `Nothing up to tick ${now.economic} is missing.` }
  }

  const within = (now, key, tick) => key === 'ends' ? G.clamp(tick, low, now.close) : G.clamp(tick, now.ends, high)
  const both = make => Object.fromEntries(['ends', 'close'].map(key => [key, make(key)]))

  G.figure('clocks', {
    claim: 'Every entry has two dates: when it happened and when we heard',
    rule: ['202', '204'],
    state: { ends: 9, close: 15, issued: ['9 9'], early: 0 },
    draw(s, v) {
      const at = plan(v), now = live(s), middle = (at.from + at.to) / 2, inside = Math.min(5.5, (s.ends + 3.5) / 2)
      const top = edge(at, s.ends, s.close), left = at.Y(s.ends + 0.5), right = at.Y(s.close + 0.5), foot = at.high - 4
      const heads = at.tight ? ['Happened\non tick', 'Heard\non tick'] : ['Happened on tick', 'Heard on tick']
      const aboard = entry => G.clamp(Math.min(s.close - entry.admitted, s.ends - entry.effective) + 1, 0, 1)
      return {
        h: at.high,
        body: [
          G.shape(`${G.path(top).d}V${foot}H${at.from}Z`, { fill: 'zone' }),
          [at.from, at.to].map((x, i) => [G.rule(x, at.Y(last), x, foot, { size: 2 }), G.text(x, 14, heads[i], { weight: 700, at: 'middle' })]),
          s.early < 0.5 && s.ends >= 4 && G.text(middle, at.Y(inside), 'In the report', { size: 14, weight: 700, tone: 'soft', at: 'middle', mid: true }),
          slots(s).map(item => past(at, s, item)),
          journal.map(entry => track(at, now, entry)),
          G.shape(G.path([[0, left], ...top, [at.knob, right]]).d, { line: 'ink', size: 4.5 }),
          journal.map(entry => ends(at, s, entry)),
          names(at, s),
          !out(s) && row(at, right, now, ['not issued yet'], aboard),
          s.early > 0 && G.group([
            G.track(ride(at, forged), { tone: 'short', size: 9, style: 'loose' }), pins(at, forged, 'short'),
            G.icon('cross', middle, at.Y((forged.effective + forged.admitted) / 2), 26, { tone: 'short' }),
          ], { fade: s.early }),
          G.knob(at.tight ? 17 : 22, left, { r: 14, way: 'v', grab: 'ends', label: 'Last tick of the period', said: `tick ${now.economic}`, now: now.economic, low, high }),
          G.knob(at.knob, right, { r: 14, way: 'v', grab: 'close', label: 'Tick on which the books close', said: `tick ${now.knowledge}`, now: now.knowledge, low, high }),
        ],
      }
    },
    grab: both(key => (now, p, _, v) => {
      const at = plan(v)
      return { [key]: within(now, key, last - (p.y - at.Y(last)) / at.step - 0.5), early: 0 }
    }),
    drop: both(key => now => ({ [key]: Math.round(now[key]) })),
    nudge: both(key => (now, { by }) => ({ [key]: within(now, key, Math.round(now[key]) + by), early: 0 })),
    pick: { close: (now, close) => ({ close: within(now, 'close', close), early: 0 }) },
    press: {
      issue: now => ({ issued: [...now.issued, `${Math.round(now.ends)} ${Math.round(now.close)}`], early: 0 }),
      early: now => ({ early: now.early ? 0 : 1 }),
    },
    say: story,
    sign: verdict,
    controls: s => [
      { kind: 'range', key: 'close', label: 'Books close on tick', min: low, max: high, show: Math.round },
      { kind: 'press', name: 'issue', label: 'Issue this report', off: out(s) || s.issued.length >= most },
      { kind: 'press', name: 'early', label: s.early ? 'Take it back' : 'Book a sale before it happens' },
    ],
    table: s => ({
      head: ['Sale', 'Happened', 'Seen', 'In the books', 'In this report'],
      rows: journal.map(entry => [`${entry.seller}, ${cr(taken(entry))}`, `tick ${entry.effective}`, `tick ${entry.observed}`, `tick ${entry.admitted}`, live(s).sales.includes(entry) ? 'yes' : 'no']),
    }),
  })
}
