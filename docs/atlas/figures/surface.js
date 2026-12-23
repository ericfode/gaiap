{
  const { G } = globalThis
  const { gaiap, h, cr, amount } = G

  const books = gaiap.run(gaiap.books(), [{ capital: { amount: 10000 } }, { buy: { units: 10, landed: 10000 } }, { sale: { units: 4, gross: 6000, fee: 200 } }])
  const [sold, fee, cost, profit] = [books.revenue, books.fees, books.costOfSales, gaiap.earnings(books)].map(x => amount(x))
  const factions = 307

  const levels = [
    { name: 'Anyone can\ncheck it', note: 'Without taking anybody’s word.' },
    { name: 'Right if the\ninputs are', note: 'If you accept the inputs you were given.' },
    { name: 'Somebody else\nconfirms it', note: 'If you also believe a second party.' },
    { name: 'Only the author\nsays so', note: 'If you take the author’s word as well.' },
  ]
  const title = d => levels[d].name.replace('\n', ' ')
  const claims = {
    sale: { name: ['4 sold at 15', '4 at 15'], value: cr(books.revenue), depth: 0, column: 0, source: 'Exchange record (quantity, price_each, total), without names', say: 'The exchange record shows four units at 15 cr, and 4 times 15 is 60. It hides the names, so it cannot prove who sold them.' },
    pilots: { name: ['Pilots'], value: '24', depth: 0, column: 1, span: 1.5, source: 'Published roster (members)', say: 'The published roster lists 24 names, and anyone can count them. That settles the length of the list and leaves open who controls the faction.' },
    battle: { name: ['Destroyed in battle', 'Destroyed'], value: '2 ships', depth: 0, column: 2.5, span: 1.5, source: 'Finished battle (ships_destroyed)', say: 'The record of a finished battle gives the number of ships destroyed, here two. It says nothing about what they cost.' },
    cost: {
      name: ['Cost of the 4', 'Cost'], value: cr(books.costOfSales), depth: 3, proven: 2, column: 0, under: 'profit', beside: ['profit'], source: 'Nothing public', paper: 'The seller’s bill', lift: ['with the bill', 'the bill'],
      say: 'The game does not publish who paid what. The seller’s bill would bring this up one level, and the profit leans on it.',
      then: 'The seller’s bill shows the same price, so two parties now say it. The profit above still leans on this figure.',
    },
    profit: { name: ['Profit'], value: cr(gaiap.earnings(books)), depth: 1, column: 0, beside: ['sale', 'cost'], source: 'A sum anyone can redo', say: `${sold} less a fee of ${fee} less a cost of ${cost} is ${profit}, and anyone can redo that. The sum is only as good as the ${cost} that hangs below it.` },
    freight: { name: ['Freight deal', 'Freight'], value: cr(800), depth: 2, column: 1, source: 'The carrier’s copy', say: 'The carrier signed the same deal and keeps a copy. The game does not publish contracts, so this cannot come up to the street.' },
    cash: {
      name: ['Cash'], value: cr(books.cash), depth: 3, proven: 2, column: 2, source: `Public field (treasury) reads 0 for all ${factions} factions`, paper: 'An outside count', lift: ['with a count', 'a count'],
      say: `The public treasury field reads 0 for all ${factions} factions, so it says nothing here. An outside count would bring this up one level.`,
      then: `Somebody outside has counted it. The public treasury field still reads 0 for all ${factions} factions, so the street cannot help.`,
    },
    debt: { name: ['Debt'], value: 'none', depth: 3, column: 3, source: 'Nothing can show it', say: 'A lender can show that a loan exists. Nobody can show that none does, so no evidence brings this one up.' },
  }
  const keys = Object.keys(claims)
  const depth = (claim, s) => Math.min(s.dug, G.mix(claim.depth, claim.proven ?? claim.depth, s.evidence))
  const linked = (k, look) => k === look || claims[look].beside?.includes(k)
  const standing = now => keys.filter(k => depth(claims[k], now) <= Math.round(now.you)).length

  const plan = ({ w }) => {
    const slim = w < 318, size = w < 620 ? 0 : w < 960 ? 1 : 2
    const [rail, label, start, gap, level, high, edge] = slim ? [20, 43, 43, 3, 92, 50, 4] : [[20, 43, Math.max(127, w * 0.3), 3, 88, 50, 4], [28, 68, 254, 10, 104, 62, 12], [30, 76, Math.max(396, w - 716), 14, 112, 72, 16]][size]
    const pitch = (w - edge - start + gap) / 4
    return {
      w, slim, size, rail, label, level, high, knob: [18, 23, 25][size], pad: [1, 14, 14][size],
      type: { level: [14, 19, 24][size], name: [13, 15, 17][size], value: [slim ? 17 : Math.min(17, w / 20), 22, 27][size] },
      reach: slim ? 0 : start - label - 6,
      place: ({ column, span = 1 }) => ({ x: start + column * pitch, wide: span * pitch - gap }),
      floor: d => level * (d + 1),
      top: d => level * d + G.mix(level - high - 4, slim ? level - high - 4 : (level - high) / 2, Math.min(d, 1)),
      all: level * 4,
    }
  }

  const car = (k, s, set, lit) => {
    const claim = claims[k], { x, wide } = set.place(claim), y = set.top(depth(claim, s)), mid = x + wide / 2
    const quiet = s.look && !linked(k, s.look), back = lit ? 'ground' : 'zone'
    const tone = lit && !quiet ? 'ground' : 'soft', line = quiet ? 'rule' : lit ? 'ink' : 'soft'
    const from = claim.under ? set.top(claims[claim.under].depth) + set.high : set.floor(0)
    const ghost = set.top(claim.proven)
    return G.group([
      claim.depth > 0 && G.track([[mid, from], [mid, y]], { style: 'hidden', size: 10, tone: line, back, cap: 'butt' }),
      G.box(x + 1, y, wide - 2, set.high, { r: 5, fill: quiet ? back : lit ? 'ink' : 'zone', line, size: 2 }),
      G.text(mid, y + set.high * 0.38, claim.name, { size: set.type.name, weight: 600, at: 'middle', tone, room: wide - set.pad }),
      G.text(mid, y + set.high * 0.81, claim.value, { size: set.type.value, weight: 800, at: 'middle', tone }),
      s.look === k && claim.proven && s.evidence === 0 && [
        G.box(x + 1, ghost, wide - 2, set.high, { r: 5, fill: back, line, size: 2, dash: '6 5' }),
        G.text(mid, ghost + set.high / 2, claim.lift, { size: set.type.name, weight: 600, at: 'middle', mid: true, tone: line, room: wide - set.pad }),
      ],
    ], { k, tap: `look:${k}`, on: s.look === k, label: `${claim.name[0]}, ${claim.value}` })
  }

  const scene = (shown, s, set, lit) => [
    G.box(0, set.floor(0), set.w, set.all - set.floor(0), { fill: lit ? 'ground' : 'zone' }),
    [1, 2].map(d => G.rule(0, set.floor(d), set.w, set.floor(d), { size: 2 })),
    shown.map(k => car(k, s, set, lit)),
  ]

  const names = (s, set) => {
    const strong = s.look ? d => d === Math.round(depth(claims[s.look], s)) : d => d <= s.you + 0.5
    if (set.slim) return levels.map((_, d) => {
      const y = set.floor(d) - set.level + 20, look = { size: set.type.level, weight: 700, mid: true, tone: strong(d) ? 'ink' : 'soft', halo: d <= s.you + 0.5 ? 'ground' : 'zone' }
      return G.group([G.box(set.label - 4, y - 14, set.w - set.label, 28, { fill: 'transparent' }), G.text(set.label, y, title(d), look)], { tap: `level:${d}`, on: d === Math.round(s.you), label: `Go to: ${title(d)}` })
    })
    return levels.map(({ name }, d) => G.group(
      G.text(set.label, set.floor(d) - set.level / 2, set.size < 2 ? name : title(d), { size: set.type.level, weight: 700, wrap: set.reach, mid: true, lead: 1.2, tone: strong(d) ? 'ink' : 'soft' }),
      { tap: `level:${d}`, on: d === Math.round(s.you), label: `Go to: ${title(d)}` },
    ))
  }

  const you = (s, now, set) => {
    const y = set.floor(s.you) - set.level / 2
    const hint = way => G.shape(`M${set.rail - 6} ${y + way * (set.knob + 7)}l6 ${way * 6} 6 ${way * -6}`, { line: 'ink', size: 3 })
    return [
      G.rule(set.rail, set.floor(0), set.rail, set.floor(3) - set.level / 2, { tone: 'ink', size: 4, cap: 'round' }),
      G.group([
        G.dot(set.rail, y, 25, { fill: 'transparent' }),
        G.dot(set.rail, y, set.knob, { fill: 'ground', line: 'ink', size: 4 }),
        G.text(set.rail, y, 'You', { size: set.type.name, weight: 800, at: 'middle', mid: true }),
        now.you > 0 && hint(-1),
        now.you < 3 && hint(1),
      ], { grab: 'you', label: 'How deep you are willing to go', said: title(Math.round(now.you)), now: now.you, low: 0, high: 3 }),
    ]
  }

  const reading = [
    now => now.evidence
      ? 'The count and the bill lifted two figures by one level. They are still private papers, so from the street you can check only three.'
      : 'From the street you can check three of the eight figures. Profit, cash and debt are all further down.',
    now => `You can redo the sum behind the profit, ${sold} less ${fee} less ${cost}. The ${cost} in it sits ${now.evidence ? 'one level' : 'two levels'} deeper.`,
    now => now.evidence
      ? 'An outside count backs the cash and the seller’s bill backs the cost. Neither can show a debt that nobody mentions.'
      : 'The carrier signed the same freight deal and keeps a copy. The figure can only be false if both papers are.',
    now => now.evidence
      ? 'Now all eight hold up, and only the claim of no debt rests on the author alone. A count finds what is there, never what was left out.'
      : 'Now all eight hold up, three of them on the author’s word alone. A deep figure may well be true, but nobody else has looked.',
  ]

  G.figure('surface', {
    claim: 'What can others check without your word?',
    rule: ['904', '1102'],
    state: { you: 0, dug: 3, evidence: 0, look: '' },
    draw(s, v) {
      const set = plan(v), light = set.floor(s.you)
      const top = k => set.top(depth(claims[k], s))
      return {
        h: set.all,
        body: [
          h`<clipPath id="lit-${v.id}"><rect x="-4" y="-4" width="${v.w + 8}" height="${light + 4}"/></clipPath>`,
          G.group(scene(keys.filter(k => top(k) + set.high > light), s, set, false)),
          h`<g clip-path="url(#lit-${v.id})">${scene(keys.filter(k => top(k) < light), s, set, true)}</g>`,
          G.rule(0, set.floor(0), v.w, set.floor(0), { tone: 'ink', size: 8 }),
          names(s, set),
          you(s, v.now, set),
        ],
      }
    },
    grab: { you: (now, p, _, v) => ({ you: G.clamp(p.y / plan(v).level - 0.5, 0, 3), look: '' }) },
    drop: { you: now => ({ you: Math.round(now.you) }) },
    nudge: { you: (now, { dx, dy }) => ({ you: G.clamp(now.you + dx - dy, 0, 3), look: '' }) },
    tap: {
      look: (now, k) => ({ look: now.look === k ? '' : k }),
      level: (now, d) => ({ you: Number(d), look: '' }),
    },
    pick: { evidence: (now, on) => ({ evidence: on ? 1 : 0, look: '' }) },
    say: now => now.look ? now.evidence && claims[now.look].then || claims[now.look].say : reading[Math.round(now.you)](now),
    sign(now) {
      const claim = claims[now.look]
      return claim
        ? { state: claim.depth ? 'unknown' : 'holds', word: claim.name[0], figure: claim.value, note: `${title(depth(claim, now))}.` }
        : { state: 'holds', word: 'Holds up', figure: `${standing(now)} of ${keys.length}`, note: levels[Math.round(now.you)].note }
    },
    enter: () => [{ set: { dug: 1 }, ms: 0 }, { set: { dug: 3 }, ms: 2200, ease: t => t * t * (3 - 2 * t) }],
    controls: [{ kind: 'switch', key: 'evidence', label: 'Add an outside count and the seller’s\u00a0bill' }],
    table: now => ({
      head: ['The report says', 'Who can check it', 'What there is to look at'],
      rows: Object.values(claims).map(claim => [`${claim.name[0]}: ${claim.value}`, title(depth(claim, now)), now.evidence && claim.paper || claim.source]),
    }),
  })
}
