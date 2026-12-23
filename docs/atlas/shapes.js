globalThis.G ??= {}
{
  const G = globalThis.G
  const h = G.h
  const two = n => Math.round(n * 100) / 100
  const at = ([x, y]) => `${two(x)} ${two(y)}`

  G.ink = tone => /^(#|var|none|url|rgb|current|transparent)/.test(tone) ? tone : `var(--${tone})`

  const heading = (a, b) => {
    const dx = b[0] - a[0], dy = b[1] - a[1], long = Math.hypot(dx, dy) || 1
    return { x: dx / long, y: dy / long, long }
  }

  G.shift = (points, by) => points.map((p, i) => {
    const before = i ? heading(points[i - 1], p) : heading(p, points[1])
    const after = i < points.length - 1 ? heading(p, points[i + 1]) : before
    const mx = -before.y - after.y, my = before.x + after.x
    const scale = by * 2 / (mx * mx + my * my || 1)
    return [p[0] + mx * scale, p[1] + my * scale]
  })

  G.path = (points, { r = 18, by = 0 } = {}) => {
    const p = by ? G.shift(points, by) : points
    const flat = [p[0]]
    let d = `M${at(p[0])}`
    for (let i = 1; i < p.length - 1; i++) {
      const a = heading(p[i - 1], p[i]), b = heading(p[i], p[i + 1])
      const cross = a.x * b.y - a.y * b.x
      const turn = Math.acos(G.clamp(a.x * b.x + a.y * b.y, -1, 1))
      if (turn < 0.01) continue
      const bend = Math.tan(turn / 2)
      const reach = Math.min(Math.max(3, r - Math.sign(cross) * by) * bend, a.long / 2, b.long / 2)
      const radius = reach / bend
      const from = [p[i][0] - a.x * reach, p[i][1] - a.y * reach]
      const to = [p[i][0] + b.x * reach, p[i][1] + b.y * reach]
      const side = Math.sign(cross)
      const centre = [from[0] - a.y * side * radius, from[1] + a.x * side * radius]
      const start = Math.atan2(from[1] - centre[1], from[0] - centre[0])
      d += `L${at(from)}A${two(radius)} ${two(radius)} 0 0 ${cross > 0 ? 1 : 0} ${at(to)}`
      for (const k of G.range(7)) {
        const angle = start + side * turn * k / 6
        flat.push([centre[0] + Math.cos(angle) * radius, centre[1] + Math.sin(angle) * radius])
      }
    }
    flat.push(p.at(-1))
    d += `L${at(p.at(-1))}`
    const legs = flat.slice(1).map((q, i) => heading(flat[i], q))
    const long = G.sum(legs, leg => leg.long)
    const find = t => {
      let left = G.clamp(t, 0, 1) * long
      let i = 0
      while (i < legs.length - 1 && left > legs[i].long) left -= legs[i++].long
      const leg = legs[i]
      return { x: flat[i][0] + leg.x * left, y: flat[i][1] + leg.y * left, angle: Math.atan2(leg.y, leg.x) * 180 / Math.PI }
    }
    return { d, long, at: find, points: p }
  }

  G.route = (a, b, { leave = 'h', arrive = leave, lean = 0.5, cut = 28 } = {}) => {
    const [ax, ay] = a, [bx, by] = b
    const dx = bx - ax, dy = by - ay, sx = Math.sign(dx) || 1, sy = Math.sign(dy) || 1
    if (Math.abs(dx) < 1 || Math.abs(dy) < 1) return [a, b]
    if (leave === 'h' && arrive === 'h') {
      const rise = Math.min(Math.abs(dy), Math.abs(dx))
      const start = ax + sx * (Math.abs(dx) - rise) * lean
      return [a, [start, ay], [start + sx * rise, by], b]
    }
    if (leave === 'v' && arrive === 'v') {
      const run = Math.min(Math.abs(dy), Math.abs(dx))
      const start = ay + sy * (Math.abs(dy) - run) * lean
      return [a, [ax, start], [bx, start + sy * run], b]
    }
    const c = Math.min(cut, Math.abs(dx), Math.abs(dy))
    return leave === 'h'
      ? [a, [bx - sx * c, ay], [bx, ay + sy * c], b]
      : [a, [ax, by - sy * c], [ax + sx * c, by], b]
  }

  const hooks = ({ k, tap, grab, tip, label, now, low, high, said, on, way }) => G.bare ? k && h` data-k="${k}"` : [
    k && h` data-k="${k}"`,
    tap && h` data-tap="${tap}" role="button" tabindex="0"${on != null && h` aria-pressed="${String(!!on)}"`}`,
    grab && h` data-grab="${grab}"${!tap && h` role="slider" tabindex="0"${now != null && h` aria-valuenow="${now}" aria-valuemin="${low}" aria-valuemax="${high}"${said && h` aria-valuetext="${said}"`}`}`}${way && h` data-way="${way}"${way === 'v' && !tap && h` aria-orientation="vertical"`}`}`,
    tip && h` data-tip="${tip}"${!tap && !grab && h` role="img" tabindex="0"`}`,
    (label || tip) && h` aria-label="${label || tip}"`,
  ]
  G.hooks = hooks

  const gone = fade => fade != null && fade <= 0

  G.group = (body, o = {}) => gone(o.fade) ? null : h`<g${hooks(o)}${o.x != null && h` transform="translate(${o.x} ${o.y ?? 0})"`}${o.fade != null && h` opacity="${o.fade}"`}>${body}</g>`

  const longest = (text, size, weight) => Math.max(...String(text).split('\n').map(line => G.width(line, size, weight)))
  G.fit = (variants, room, size = 15, weight = 500) => [variants].flat().find(text => text != null && longest(text, size, weight) <= room)

  G.text = (x, y, text, { size = 15, weight = 500, at = 'start', tone = 'ink', mid = false, wrap = 0, lead = 1.25, room = Infinity, fade, halo, k, mono } = {}) => {
    const chosen = G.bare ? null : Array.isArray(text) || room < Infinity ? G.fit(text, room, size, weight) : text
    if (chosen == null || gone(fade)) return null
    const lines = wrap ? G.wrap(chosen, wrap, size, weight) : String(chosen).split('\n')
    const top = y + (mid ? size * 0.35 - (lines.length - 1) * size * lead / 2 : 0)
    return h`<text aria-hidden="true"${k && h` data-k="${k}"`} x="${x}" y="${top}" font-size="${size}" font-weight="${weight}"${at !== 'start' && h` text-anchor="${at}"`} fill="${G.ink(tone)}"${fade != null && h` opacity="${fade}"`}${mono && h` font-family="Overpass Mono, ui-monospace, monospace"`}${halo && h` data-halo stroke="${G.ink(halo === true ? 'ground' : halo)}" stroke-width="5" stroke-linejoin="round" paint-order="stroke"`}>${
      lines.length === 1 ? lines[0] : lines.map((line, i) => h`<tspan x="${x}" y="${top + i * size * lead}">${line}</tspan>`)}</text>`
  }

  G.box = (x, y, w, high, { r = 0, fill = 'zone', line, size = 2, fade, dash, ...o } = {}) =>
    h`<rect${hooks(o)} x="${x}" y="${y}" width="${Math.max(0, w)}" height="${Math.max(0, high)}"${r > 0 && h` rx="${Math.min(r, w / 2, high / 2)}"`} fill="${G.ink(fill)}"${line && h` stroke="${G.ink(line)}" stroke-width="${size}"`}${dash && h` stroke-dasharray="${dash}"`}${fade != null && h` opacity="${fade}"`}/>`

  G.dot = (x, y, r, { fill = 'ground', line, size = 2, fade, dash, ...o } = {}) =>
    h`<circle${hooks(o)} cx="${x}" cy="${y}" r="${Math.max(0, r)}" fill="${G.ink(fill)}"${line && h` stroke="${G.ink(line)}" stroke-width="${size}"`}${dash && h` stroke-dasharray="${dash}"`}${fade != null && h` opacity="${fade}"`}/>`

  G.rule = (x0, y0, x1, y1, { tone = 'rule', size = 1, dash, fade, cap } = {}) =>
    h`<line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y1}" stroke="${G.ink(tone)}" stroke-width="${size}"${dash && h` stroke-dasharray="${dash}"`}${cap && h` stroke-linecap="${cap}"`}${fade != null && h` opacity="${fade}"`}/>`

  G.shape = (d, { fill = 'none', line, size = 2, fade, dash, cap = 'round', ...o } = {}) =>
    h`<path${hooks(o)} d="${d}" fill="${G.ink(fill)}"${line && h` stroke="${G.ink(line)}" stroke-width="${size}" stroke-linecap="${cap}" stroke-linejoin="round"`}${dash && h` stroke-dasharray="${dash}"`}${fade != null && h` opacity="${fade}"`}/>`

  G.track = (points, { tone = 'trade', size = 10, style = 'open', r = 18, by = 0, fade, back = 'ground', cap = 'round', ...o } = {}) => {
    const { d } = G.path(points, { r, by })
    const hit = o.tap || o.tip ? G.shape(d, { line: 'transparent', size: Math.max(28, size + 12) }) : null
    const body =
      style === 'planned' ? [G.shape(d, { line: tone, size, cap }), G.shape(d, { line: back, size: Math.max(1, size - 5), cap })]
      : style === 'hidden' ? [G.shape(d, { line: tone, size, cap: 'butt', dash: `${Math.max(7, size)} ${Math.max(5, size * 0.6)}` }), G.shape(d, { line: back, size: Math.max(1, size - 5), cap: 'butt' })]
      : style === 'loose' ? G.shape(d, { line: tone, size: Math.max(3, size * 0.5), dash: `0 ${size}` })
      : [tone === 'goods' && G.shape(d, { line: 'goods-edge', size: size + 2.5, cap }), G.shape(d, { line: tone, size, cap })]
    return G.group([body, hit], { ...o, fade })
  }

  G.stop = (x, y, { r = 10, wide = 0, tall = 0, tone = 'ink', fill = 'ground', size = 4.5, fade, ...o } = {}) =>
    G.group([
      o.tap || o.tip ? G.box(x - wide / 2 - 22, y - tall / 2 - 22, wide + 44, tall + 44, { fill: 'transparent' }) : null,
      wide || tall
        ? G.box(x - wide / 2 - r, y - tall / 2 - r, wide + r * 2, tall + r * 2, { r, fill, line: tone, size })
        : G.dot(x, y, r, { fill, line: tone, size }),
    ], { ...o, fade })

  G.gate = (x, y, { tone = 'ink', long = 26, upright = true, open = false } = {}) => {
    const half = long / 2
    const bar = open ? 6 : half
    return h`<g>${upright
      ? [G.rule(x, y - half, x, y - half + bar, { tone, size: 6, cap: 'round' }), G.rule(x, y + half, x, y + half - bar, { tone, size: 6, cap: 'round' })]
      : [G.rule(x - half, y, x - half + bar, y, { tone, size: 6, cap: 'round' }), G.rule(x + half, y, x + half - bar, y, { tone, size: 6, cap: 'round' })]}</g>`
  }

  G.train = (path, t, { tone = 'trade', long = 26, high = 14, label, fade, k } = {}) => {
    const spot = path.at(t)
    return h`<g${k && h` data-k="${k}"`}${fade != null && h` opacity="${fade}"`}>
      <g transform="translate(${spot.x} ${spot.y}) rotate(${spot.angle})">${[
        G.box(-long / 2 - 2, -high / 2 - 2, long + 4, high + 4, { r: 6, fill: 'ground' }),
        G.box(-long / 2, -high / 2, long, high, { r: 4.5, fill: tone }),
        G.box(-long / 2 + 5, -2.5, long - 14, 5, { r: 1.5, fill: 'ground' }),
      ]}</g>${label && G.text(spot.x, spot.y - high - 3, label, { size: 14, weight: 700, at: 'middle', halo: true })}</g>`
  }

  G.zone = (x, y, w, high, { cut = 26, fill = 'zone', line, label, tone = 'soft', dash, ...o } = {}) => {
    const c = Math.min(cut, w / 3, high / 3)
    const d = `M${two(x + c)} ${two(y)}H${two(x + w - c)}L${two(x + w)} ${two(y + c)}V${two(y + high - c)}L${two(x + w - c)} ${two(y + high)}H${two(x + c)}L${two(x)} ${two(y + high - c)}V${two(y + c)}Z`
    return [G.shape(d, { fill, line, dash, ...o }), label && G.text(x + c, y + 24, label, { size: 14, weight: 700, tone })]
  }

  G.span = (x0, x1, y, { label, tone = 'ink', side = 'above', size = 14, weight = 700, tick = 7, at = 'middle' } = {}) => {
    const up = side === 'above' ? -1 : 1
    const x = at === 'middle' ? (x0 + x1) / 2 : at === 'start' ? x0 : x1
    return [
      G.shape(`M${two(x0)} ${two(y - up * tick)}V${two(y)}H${two(x1)}V${two(y - up * tick)}`, { line: tone, size: 2, cap: 'butt' }),
      label && G.text(x, y + (up < 0 ? -8 : size + 5), label, { size, weight, at, tone }),
    ]
  }

  G.knob = (x, y, { r = 18, way = 'h', tone = 'ink', grab, label, now, low, high, said, k, fade } = {}) => {
    if (G.bare) return null
    const a = r * 0.22, b = r * 0.28, turn = way === 'v' ? 90 : 0
    return G.group([
      G.dot(x, y, Math.max(24, r + 6), { fill: 'transparent' }),
      G.dot(x, y, r, { fill: 'ground', line: tone, size: 4 }),
      h`<g transform="translate(${x} ${y}) rotate(${turn})">${G.shape(`M${two(-a)} ${two(-b)}l${two(-b)} ${two(b)} ${two(b)} ${two(b)}M${two(a)} ${two(-b)}l${two(b)} ${two(b)} ${two(-b)} ${two(b)}`, { line: tone, size: 2.5 })}</g>`,
    ], { grab, label, now, low, high, said, way, k, fade })
  }

  G.strip = (x, y, px, high, parts, { size = 15, weight = 700, gap = 2, pad = 12, least = 0 } = {}) => {
    let end = x
    const body = parts.filter(part => part.value > least).map(part => {
      const from = end, wide = part.value * px
      end += wide
      const { value, label, tone = 'ink', ink = tone === 'goods' ? 'on-goods' : 'ground', style, fade, ...o } = part
      const look = style === 'open' ? { fill: 'ground', line: tone, dash: '5 4' } : { fill: tone }
      const inside = style === 'open' && ink === 'ground' ? 'ink' : ink
      return G.group([
        G.box(from + gap / 2, y, wide - gap, high, look),
        label && G.text(from + wide / 2, y + high / 2, [label].flat(), { size, weight, at: 'middle', mid: true, tone: inside, room: wide - pad }),
      ], { ...o, fade })
    })
    return { body, end }
  }

  G.ticket = (x, y, w, high, { fill = 'ground', line = 'ink', size = 2, notch = 6, tear, ...o } = {}) => {
    const m = y + high / 2
    const edge = `M${two(x)} ${two(y)}H${two(x + w)}V${two(m - notch)}A${notch} ${notch} 0 0 0 ${two(x + w)} ${two(m + notch)}V${two(y + high)}H${two(x)}V${two(m + notch)}A${notch} ${notch} 0 0 0 ${two(x)} ${two(m - notch)}Z`
    return G.group([G.shape(edge, { fill, line, size }), tear && G.rule(x + tear, y + 4, x + tear, y + high - 4, { tone: line, size: 2, dash: '1 5', cap: 'round' })], o)
  }

  G.axis = (x0, x1, y, ticks, { size = 14, tone = 'soft', tick = 6, title, up = false } = {}) => {
    let free = -Infinity
    const way = up ? -1 : 1
    const labels = ticks.map(({ at, label, strong }) => {
      const wide = G.width(label, size, strong ? 800 : 500)
      const from = G.clamp(at - wide / 2, x0 - 6, x1 + 6 - wide)
      if (from < free) return null
      free = from + wide + 10
      return G.text(from, y + way * tick + (up ? -5 : size + 3), label, { size, weight: strong ? 800 : 500, tone: strong ? 'ink' : tone })
    })
    return [
      G.rule(x0, y, x1, y, { tone: 'ink', size: 2 }),
      ticks.map(({ at }) => G.rule(at, y, at, y + way * tick, { tone: 'ink', size: 2 })),
      labels,
      title && G.text(x1, y + way * tick + (up ? -5 : size + 3) + way * (size + 6), title, { size, weight: 600, tone, at: 'end' }),
    ]
  }

  G.arrow = (points, { tone = 'ink', size = 2.5, r = 12, head = 9, fade, dash } = {}) => {
    const path = G.path(points, { r })
    const end = path.at(1)
    return h`<g${fade != null && h` opacity="${fade}"`}>${G.shape(path.d, { line: tone, size, dash })}<path d="M0 0L${-head} ${-head * 0.62}V${head * 0.62}Z" transform="translate(${end.x + Math.cos(end.angle * Math.PI / 180) * head * 0.5} ${end.y + Math.sin(end.angle * Math.PI / 180) * head * 0.5}) rotate(${end.angle})" fill="${G.ink(tone)}"/></g>`
  }

  G.ribbon = (x0, y0, x1, y1, size, { tone = 'trade', lean = 0.5, fade = 1, ...o } = {}) => {
    const dx = x1 - x0, dy = y1 - y0
    const rise = Math.abs(dy), room = Math.abs(dx)
    const slope = Math.min(rise, room * 0.8)
    const start = x0 + (room - slope) * lean
    const points = rise < 0.5 ? [[x0, y0], [x1, y1]] : [[x0, y0], [start, y0], [start + slope, y1], [x1, y1]]
    return G.shape(G.path(points, { r: Math.max(12, size * 0.75) }).d, { line: tone, size: Math.max(1.25, size), cap: 'butt', fade, ...o })
  }
}
