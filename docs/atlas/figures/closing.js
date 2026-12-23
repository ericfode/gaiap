{
  const { G } = globalThis
  const { cr, clamp } = G

  const moved = 240000, limit = 0.01, most = 2000, across = 0.0185
  const percent = share => `${(share * 100).toFixed(2)}%`
  const facts = s => {
    const missing = G.snap(s.missing, 100), found = G.snap(s.found, 100), gaps = missing + found
    return { missing, found, gaps, all: moved + gaps, share: gaps / (moved + gaps), net: Math.abs(missing - found), sound: gaps / (moved + gaps) <= limit }
  }
  const plan = v => {
    const tight = v.narrow, size = tight ? 14 : 16, thin = tight ? 26 : 34, high = tight ? 46 : 60
    const top = size + 12, lens = top + thin + (tight ? 58 : 66), right = v.w - (tight ? 16 : 20)
    return { w: v.w, tight, size, thin, high, top, lens, base: lens + high, right, X: gaps => gaps / (moved * across) * right }
  }

  G.figure('closing', {
    claim: 'A gap never stops the week from closing',
    rule: ['805', '801', '803'],
    state: { missing: 1200, found: 800 },
    draw(s, v) {
      const p = plan(v), f = facts(s), { X, lens, high, size } = p
      const gate = X(limit * moved / (1 - limit)), one = X(s.missing), two = X(s.missing + s.found), start = p.w * (1 - across), word = f.sound ? 'build' : 'short'
      const block = (from, to, tone, name, value) => to - from > 1 && [
        G.box(from + 1.5, lens + 1.5, Math.max(1, to - from - 3), high - 3, { fill: 'ground', line: tone, dash: '6 4', size: 2.5 }),
        G.text((from + to) / 2, lens + high / 2, [`${name} ${G.amount(value)}`, `${name}\n${G.amount(value)}`, G.amount(value)], { size, weight: 700, at: 'middle', mid: true, tone, room: to - from - (p.tight ? 24 : 34) }),
      ]
      const low = p.base + 46
      return {
        h: low + size + (p.tight ? 66 : 48),
        body: [
          G.text(0, p.top - 10, [`All credits that came in or went out: ${cr(f.all)}`, `All that moved: ${cr(f.all)}`], { size, weight: 700, room: p.w }),
          G.box(0, p.top, p.w, p.thin, { fill: 'trade' }),
          G.shape(`M${start} ${p.top + p.thin}H${p.w}L${p.right} ${lens - 4}H0z`, { fill: 'zone' }),
          G.box(start, p.top, p.w - start, p.thin, { fill: 'ink' }),
          G.text(p.right - 10, lens - 14, ['What nobody can explain, much larger', 'Unexplained, larger'], { size, weight: 700, at: 'end', room: p.w * 0.46 }),
          G.box(0, lens, gate, high, { fill: 'zone' }),
          block(0, one, 'short', 'Missing', f.missing), block(one, two, 'ink', 'Found', f.found),
          G.rule(gate, lens - 6, gate, p.base + 12, { tone: 'ink', size: 4 }),
          G.text(gate - 8, p.base + 26, ['Up to 1%: sound', 'Sound'], { size, weight: f.sound ? 800 : 500, at: 'end', tone: f.sound ? 'ink' : 'soft', room: gate - 10 }),
          G.text(gate + 8, p.base + 26, ['Above 1%: unsure', 'Unsure'], { size, weight: f.sound ? 500 : 800, tone: f.sound ? 'soft' : 'ink', room: p.w - gate - 10 }),
          G.rule(0, low + 4, two, low + 4, { tone: word, size: 5 }),
          G.text(0, low + 28, [`Together ${cr(f.gaps)}, which is ${percent(f.share)} of all that moved`, `Together ${cr(f.gaps)}, ${percent(f.share)}`], { size, weight: 800, room: p.w }),
          f.missing > 0 && f.found > 0 && G.text(0, low + 50, [`Never set one against the other: that would hide all but ${cr(f.net)}`, `One less the other would\nhide all but ${cr(f.net)}`], { size, weight: 500, tone: 'soft', room: p.w }),
          G.knob(one, lens + high * (p.tight ? 0.2 : 0.24), { r: p.tight ? 12 : 14, grab: 'missing', label: 'Credits missing', said: cr(f.missing), now: f.missing / 100, low: 0, high: most / 100 }),
          G.knob(two, lens + high * (p.tight ? 0.8 : 0.76), { r: p.tight ? 12 : 14, grab: 'found', label: 'Credits found', said: cr(f.found), now: f.found / 100, low: 0, high: most / 100 }),
        ],
      }
    },
    grab: {
      missing: (s, p, _, v) => ({ missing: clamp(G.snap(p.x / plan(v).X(1), 100), 0, most) }),
      found: (s, p, _, v) => ({ found: clamp(G.snap(p.x / plan(v).X(1) - s.missing, 100), 0, most) }),
    },
    nudge: {
      missing: (s, { by }) => ({ missing: clamp(s.missing + by * 100, 0, most) }),
      found: (s, { by }) => ({ found: clamp(s.found + by * 100, 0, most) }),
    },
    say: s => {
      const f = facts(s)
      if (!f.gaps) return 'Every purse was counted and everything has a receipt. The week closes, and the next one opens from the count.'
      return f.sound ? 'The week closes. The gap stays on its own line until a record explains it, and the next week opens from the count.'
        : 'The week closes all the same, and every result carries the mark. Look for the missing records before you act on a small difference.'
    },
    sign: s => {
      const f = facts(s)
      return f.sound ? { state: 'holds', word: 'Closed, sound', figure: percent(f.share), note: f.gaps ? 'You can act on these numbers.' : 'Nothing is unexplained.' }
        : { state: 'unknown', word: 'Closed, unsure', figure: percent(f.share), note: 'Answer the open questions first.' }
    },
    tries: [['12 missing, 8 found', 1200, 800], ['20 missing, 12 found', 2000, 1200], ['Everything explained', 0, 0]].map(([name, missing, found]) => ({ name, set: { missing, found }, ms: 700 })),
    table: s => ({
      head: ['Missing', 'Found', 'Together', 'All that moved', 'Share', 'The books'],
      rows: [{ missing: 1200, found: 800 }, { missing: 2000, found: 1200 }, s].map(one => {
        const f = facts(one)
        return [cr(f.missing), cr(f.found), cr(f.gaps), cr(f.all), percent(f.share), f.sound ? 'sound' : 'unsure']
      }),
    }),
  })
}
