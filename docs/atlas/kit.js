globalThis.G ??= {}
{
  const G = globalThis.G

  class Raw {
    constructor(text) { this.text = text }
    toString() { return this.text }
  }

  const entity = c => `&#${c.charCodeAt(0)};`
  const show = v =>
    v == null || typeof v === 'boolean' ? ''
    : v instanceof Raw ? v.text
    : Array.isArray(v) ? v.map(show).join('')
    : typeof v === 'number' ? String(Math.round(v * 100) / 100)
    : String(v).replace(/[&<>"']/g, entity)

  G.raw = text => new Raw(String(text))
  G.h = (parts, ...values) => new Raw(parts.reduce((all, part, i) => all + show(values[i - 1]) + part))

  const minus = '\u2212'
  const nbsp = '\u00a0'
  const grouped = n => String(n).replace(/\B(?=(\d{3})+$)/g, ',')
  const signed = (x, sign) => x < 0 ? minus : sign && x > 0 ? '+' : ''

  G.num = (x, { sign = false } = {}) => {
    const n = Math.round(x)
    return signed(n, sign) + grouped(Math.abs(n))
  }

  G.amount = (centi, { sign = false } = {}) => {
    const n = Math.round(centi)
    const c = Math.abs(n)
    const part = c % 100
    return signed(n, sign) + grouped(Math.floor(c / 100)) + (part ? `.${String(part).padStart(2, '0')}` : '')
  }

  G.cr = (centi, options) => `${G.amount(centi, options)}${nbsp}cr`

  G.brief = (centi, { sign = false } = {}) => {
    const c = Math.abs(centi) / 100
    const [n, unit] = c >= 1e9 ? [c / 1e9, 'B'] : c >= 1e6 ? [c / 1e6, 'M'] : c >= 1e4 ? [c / 1e3, 'K'] : [c, '']
    const digits = unit && n < 100 ? 1 : 0
    return `${signed(centi, sign)}${unit ? n.toFixed(digits).replace(/\.0$/, '') : grouped(Math.round(n))}${unit}${nbsp}cr`
  }

  G.count = (n, one, many = `${one}s`) => `${G.num(n)}${nbsp}${Math.abs(n) === 1 ? one : many}`

  const small = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
  G.word = n => small[n] ?? G.num(n)
  G.capital = text => text.charAt(0).toUpperCase() + text.slice(1)
  G.list = items => items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} and ${items.at(-1)}`

  G.clamp = (x, low, high) => Math.min(high, Math.max(low, x))
  G.sum = (items, pick = x => x) => items.reduce((all, item) => all + pick(item), 0)
  G.range = (n, from = 0) => Array.from({ length: n }, (_, i) => i + from)
  G.snap = (x, step) => Math.round(x / step) * step

  G.mix = (a, b, t) => {
    if (typeof a === 'number' && typeof b === 'number') return a + (b - a) * t
    if (Array.isArray(a) && Array.isArray(b) && a.length === b.length) return b.map((x, i) => G.mix(a[i], x, t))
    if (a && b && typeof a === 'object' && typeof b === 'object' && !Array.isArray(a) && !Array.isArray(b))
      return Object.fromEntries(Object.entries(b).map(([k, x]) => [k, k in a ? G.mix(a[k], x, t) : x]))
    return b
  }

  const parse = (markup, svg) => {
    const box = document.createElement('template')
    box.innerHTML = svg ? `<svg>${markup}</svg>` : String(markup)
    return svg ? box.content.firstChild : box.content
  }

  const keyOf = node => {
    const kind = ['data-k', 'data-grab', 'data-tap'].find(name => node.hasAttribute?.(name))
    return kind ? `${kind}:${node.getAttribute(kind)}` : null
  }

  const morph = (a, b) => {
    if (a.nodeType !== 1) {
      if (a.data !== b.data) a.data = b.data
      return
    }
    for (const { name, value } of b.attributes) if (a.getAttribute(name) !== value) a.setAttribute(name, value)
    for (const { name } of [...a.attributes]) if (!b.hasAttribute(name)) a.removeAttribute(name)
    children(a, b)
  }

  const pairs = (olds, wanted) => {
    const keyed = new Map(), loose = []
    for (const old of olds) {
      const key = keyOf(old)
      if (key == null) loose.push(old)
      else if (!keyed.has(key)) keyed.set(key, old)
    }
    let next = 0
    return wanted.map(node => {
      const key = keyOf(node)
      if (key == null) return loose[next]?.nodeName === node.nodeName ? loose[next++] : (next++, null)
      const old = keyed.get(key)
      keyed.delete(key)
      return old?.nodeName === node.nodeName ? old : null
    })
  }

  const children = (a, b) => {
    const wanted = [...b.childNodes], olds = [...a.childNodes]
    const kept = pairs(olds, wanted), staying = new Set(kept)
    for (const old of olds) if (!staying.has(old)) old.remove()
    let at = a.firstChild
    wanted.forEach((node, i) => {
      const old = kept[i]
      if (!old) return a.insertBefore(node, at)
      if (old === at) at = at.nextSibling
      else a.insertBefore(old, at)
      morph(old, node)
    })
  }

  const stops = node => [...node?.querySelectorAll('[tabindex],button,input') ?? []]
  const stays = held => held.isConnected && held.tabIndex >= 0
  const returnTo = (node, held, was) => {
    const left = stops(node), key = keyOf(held), twins = list => list.filter(one => key && keyOf(one) === key)
    return stays(held) ? held : twins(left)[twins(was).indexOf(held)] ?? left[Math.min(was.indexOf(held), left.length - 1)] ?? stops(node.closest('.fig'))[0]
  }

  G.center = child => {
    const row = child?.closest('ol'), [seat, room] = [child, row].map(node => node?.getBoundingClientRect())
    if (row) row.scrollLeft += seat.left + seat.width / 2 - room.left - room.width / 2
  }

  G.paint = (node, markup) => {
    const held = document.activeElement, was = held !== node && node.contains(held) ? stops(node) : null
    children(node, parse(markup, node instanceof SVGElement))
    if (was && !(document.activeElement === held && stays(held))) returnTo(node, held, was)?.focus({ preventScroll: true })
  }
}
