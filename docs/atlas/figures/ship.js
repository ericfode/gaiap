{
  const { G } = globalThis
  const { h, cr, count } = G

  const price = 40000, life = 200, bite = price / life, claim = 15000
  const repair = { cost: 1000, trips: [50, 100, 150] }
  const left = trip => price - trip * bite
  const repairs = trip => repair.trips.filter(due => trip >= due)

  const riding = trip => trip === 0 ? `No trips yet. Records of ships like this support a life of ${life} trips, so each trip will use up ${cr(bite)} of the ${cr(price)} price.`
    : trip === life ? `After ${life} trips the whole price is used up. The ship may still fly, but there is no cost left in it to spread.`
    : `After ${count(trip, 'trip')}, ${cr(trip * bite)} of the price is used up and ${cr(left(trip))} is still in the ship. ${repairs(trip).length ? 'Routine repairs add nothing to it, so their cost is gone the same day.' : `Each trip takes another ${cr(bite)}.`}`
  const lost = trip => trip === life ? 'The ship is gone, but its price was already used up. Nothing more is lost that day.'
    : `The ship is gone, and the ${cr(left(trip))} it had not used up is lost that day. The claim is not money until the insurer agrees.`
  const agreed = loss => {
    const net = loss - claim
    const hides = net > 0 ? `because a single line of ${cr(net)} would hide a loss of ${cr(loss)}`
      : net < 0 && loss ? `because a single gain of ${cr(-net)} would hide a loss of ${cr(loss)}`
      : loss ? 'because the two would cancel out and hide the loss' : 'and the used up price stays used up'
    return `The insurer agrees to pay ${cr(claim)}. It goes on a line of its own, ${hides}.`
  }

  const phase = (t, from, to) => G.clamp((t - from) / (to - from), 0, 1)
  const place = v => {
    const tight = v.w < 620, top = tight ? 90 : 104, high = tight ? 68 : 88, drop = high + (tight ? 54 : 60), start = tight ? 18 : 22, span = v.w - start * 2
    return { width: v.w, tight, top, high, drop, start, end: start + span, px: span / price, step: span / life, floor: top + drop + high + 3, knob: tight ? 16 : 20, size: tight ? 14 : 16, X: trip => start + trip / life * span }
  }

  const slab = (at, x, y, wide, grey) => [
    grey < 1 && G.box(x, y, wide, at.high * (1 - grey), { fill: 'goods' }), grey > 0 && G.box(x, y + at.high * (1 - grey), wide, at.high * grey, { fill: 'soft' }),
    G.shape(G.range(Math.max(0, Math.ceil(wide / at.step) - 1), 1).map(i => `M${x + i * at.step} ${y}v${at.high}`).join(''), { line: 'ground', size: at.tight ? 0.5 : 1, cap: 'butt', fade: 0.4 }),
  ]
  const words = (at, from, to, y, variants, tone) => {
    const size = at.tight ? 16 : 24, wide = text => Math.max(...text.split('\n').map(line => G.width(line, size, 800))), x = (from + to) / 2
    const text = variants.find(text => wide(text) <= to - from - 10)
    return text && [
      G.box(x - wide(text) / 2 - 7, y + at.high / 2 - size * 0.7 * text.split('\n').length, wide(text) + 14, size * 1.4 * text.split('\n').length, { fill: tone }),
      G.text(x, y + at.high / 2, text, { size, weight: 800, at: 'middle', mid: true, tone: tone === 'goods' ? 'on-goods' : 'ground' }),
    ]
  }

  const thud = (s, height) => Math.abs(Math.sin(s.thud * Math.PI * 2)) * (1 - s.thud) ** 2 * height
  const used = (s, at) => {
    const edge = at.X(s.trip), sum = cr(Math.round(s.trip) * bite)
    return [slab(at, at.start, at.top, edge - at.start, 1), words(at, at.start, edge - at.knob, at.top, [`${sum} used up`, `${sum}\nused up`, sum], 'soft')]
  }
  const never = (s, at) => {
    const edge = at.X(s.trip), from = edge + at.knob, trips = life - Math.round(s.trip)
    return s.lost && trips > 0 && [
      G.box(edge + 2, at.top + 1, at.end - edge - 3, at.high - 2, { fill: 'none', line: 'soft', dash: '5 5' }),
      s.fall === 1 && G.text((from + at.end) / 2, at.top + at.high / 2, [`${count(trips, 'trip')} it will never make`, `${count(trips, 'trip')} never made`], { size: at.size, weight: 600, at: 'middle', mid: true, tone: 'soft', room: at.end - from - 16 }),
    ]
  }
  const rest = (s, at) => {
    const edge = at.X(s.trip), wide = at.end - edge, sum = cr(left(Math.round(s.trip))), grey = phase(s.thud, 0, 0.2)
    const y = at.top + at.drop * s.fall - thud(s, 24), tone = grey > 0.5 ? 'soft' : 'goods', down = s.fall === 1
    return wide > 0.5 && [
      slab(at, edge, y, wide, grey),
      words(at, edge + (down ? 0 : at.knob), at.end, y, down ? [`${sum} lost in one day`, `${sum}\nlost`, sum] : [`${sum} still in the ship`, `${sum}\nstill in it`, sum], tone),
    ]
  }

  const note = `Repair, ${cr(repair.cost)}`
  const mended = (s, at) => repairs(s.trip).map((due, i) => {
    const wide = repair.cost * at.px, x = at.X(due) - wide, fall = phase(s.trip, due, due + 6) ** 2
    const y = at.top + at.drop * fall - thud(s, 14 * left(s.trip) / price), end = Math.max(x + wide - 4, at.start + G.width(note, at.size, 600))
    return [
      G.box(x, y, wide - 1, at.high, { fill: 'soft' }),
      fall === 1 && G.icon('wrench', x + wide / 2, y - 14, at.tight ? 16 : 20, { tone: 'soft' }),
      fall === 1 && !i && (!s.lost || at.X(s.trip) > end + 6) && G.text(end, at.floor + 22, note, { size: at.size, weight: 600, at: 'end' }),
    ]
  })
  const ground = (s, at) => {
    const long = G.width('Gone the same day', at.size, 600), room = at.X(repair.trips[0]) - repair.cost * at.px - at.start - 12, whole = long < room
    return [
      G.rule(at.start, at.floor, at.end, at.floor, { tone: 'ink', size: 3 }),
      (!s.fall || at.X(s.trip) > at.start + (whole ? long : room) + 8) && G.text(at.start, at.top + at.drop + at.high / 2, whole ? 'Gone the same day' : 'Gone the\nsame day', { size: at.size, weight: 600, tone: 'soft', mid: true }),
    ]
  }

  const vessel = (s, at) => {
    const x = at.X(s.trip), size = at.tight ? 42 : 54, y = at.top - size * 0.56, away = size * 0.66
    const text = `${s.lost ? 'Lost on trip' : 'Trip'} ${Math.round(s.trip)}`, fits = x + away + G.width(text, at.size + 1, 700) < at.width
    return [
      h`<g transform="translate(${x} ${y + (at.drop - (at.tight ? 0 : 4)) * s.fall}) rotate(${90 + 90 * s.fall})">${G.icon('ship', 0, 0, size, { tone: s.fall === 1 ? 'soft' : 'ink' })}</g>`,
      G.text(x + (fits ? away : -away), y, text, { size: at.size + 1, weight: 700, mid: true, at: fits ? 'start' : 'end' }),
    ]
  }

  const cover = (s, at) => {
    const wide = claim * at.px, high = at.tight ? 42 : 48, x = Math.min(at.X(s.trip), at.end - wide), y = at.floor + (at.tight ? 14 : 18)
    const sum = cr(claim), text = s.paid ? [`${sum} owed by the insurer`, `${sum} agreed`] : [`Claim for ${sum}, not agreed`, `Claim, ${sum}`]
    return s.thud > 0.6 && G.group([
      G.box(x + 1.5, y, wide - 3, high, { fill: 'ground', line: 'ink', size: 3 }),
      s.paid > 0 && G.box(x, y, wide * s.paid, high, { fill: 'ink' }),
      s.paid % 1 === 0 && G.text(x + wide / 2, y + high / 2, text, { size: at.tight ? 15 : 17, weight: 700, at: 'middle', mid: true, tone: s.paid ? 'ground' : 'ink', room: wide - 12 }),
    ], { fade: phase(s.thud, 0.6, 1) })
  }

  const lose = [{ set: { lost: true }, ms: 0 }, { set: { fall: 1 }, ms: 460, ease: t => t * t }, { set: { thud: 1 }, ms: 700, ease: t => t }]
  const whole = { lost: false, fall: 0, thud: 0, paid: 0 }
  const trips = x => ({ trip: G.clamp(Math.round(x), 0, life) })

  G.figure('ship', {
    claim: 'A ship is paid for one trip at a time',
    rule: ['300'],
    state: { trip: 80, ...whole },
    draw(s, v) {
      const at = place(v)
      return {
        h: at.floor + (at.tight ? 62 : 74),
        body: [
          G.group([
            G.text(0, 18, `${cr(price)} buys ${life} trips, ${cr(bite)} each`, { size: at.tight ? 16 : 19, weight: 700 }),
            used(s, at), never(s, at), ground(s, at), mended(s, at), rest(s, at), vessel(s, at), cover(s, at),
          ]),
          G.knob(at.X(s.trip), at.top + at.high / 2, { r: at.knob, grab: 'ship', label: 'Trips made', now: v.now.trip, low: 0, high: life }),
        ],
      }
    },
    grab: { ship: (now, p, _, v) => trips((p.x - place(v).start) / place(v).step) },
    nudge: { ship: (now, { by }) => trips(now.trip + by * 5) },
    press: { lose: now => now.lost ? { set: whole, ms: 500 } : lose, agree: () => ({ set: { paid: 1 }, ms: 800 }) },
    enter: now => [{ set: { trip: 0 }, ms: 0 }, { set: { trip: now.trip }, ms: 2200 }],
    say: s => !s.lost ? riding(s.trip) : s.paid ? agreed(left(s.trip)) : lost(s.trip),
    sign: s => s.lost
      ? { state: left(s.trip) ? 'draws' : 'holds', word: 'Lost in one day', figure: cr(-left(s.trip)), note: s.paid ? `The ${cr(claim)} from the insurer has its own line.` : 'The claim counts as nothing yet.' }
      : { state: 'holds', word: 'Still in the ship', figure: cr(left(s.trip)), note: `${count(life - s.trip, 'trip')} at ${cr(bite)} each.` },
    controls: s => [
      { kind: 'press', name: 'lose', label: s.lost ? 'Bring it back' : 'Lose the ship on this trip' },
      s.lost && { kind: 'press', name: 'agree', label: `The insurer agrees to ${cr(claim)}`, off: s.paid === 1 },
    ],
    table: s => ({
      head: ['', 'cr'],
      rows: [
        ['Paid for the ship', cr(price)], ['Used up by trips', cr(s.trip * bite)], [s.lost ? 'Lost with the ship' : 'Still in the ship', cr(left(s.trip))],
        ['Repairs, gone the same day', cr(repairs(s.trip).length * repair.cost)], ['Owed by the insurer', cr(s.paid ? claim : 0)],
      ],
    }),
  })
}
