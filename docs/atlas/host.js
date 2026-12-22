globalThis.G ??= {}
{
  const G = globalThis.G
  const h = G.h
  G.figures ??= {}
  G.states ??= {}
  G.figure = (id, spec) => { G.figures[id] = { id, ...spec } }

  const still = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')
  const ease = t => t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2
  const alike = (a, b) => JSON.stringify(a) === JSON.stringify(b)
  const matches = (set, now) => Object.entries(set).every(([k, x]) => alike(now[k], x))
  const split = text => {
    const i = text.indexOf(':')
    return i < 0 ? [text, undefined] : [text.slice(0, i), text.slice(i + 1)]
  }
  const plain = said => String(said).replace(/<[^>]+>/g, '')
  const shown = (c, now) => c.show ? c.show(now[c.key]) : now[c.key]
  const calm = () => still?.matches

  const stages = (change, now) => {
    const list = Array.isArray(change) ? change : 'set' in change ? [change] : [{ set: change }]
    return list.reduce((all, { set, ms = 420, ease }) => [...all, { state: { ...(all.at(-1)?.state ?? now), ...set }, ms, ease }], [])
  }

  const ride = (path, start, { begin, draw, done, pace = 1 }) => {
    let frame = 0
    const next = ([stage, ...rest], from) => {
      if (!stage) return done?.()
      begin(stage.state)
      const arrive = () => {
        draw(stage.state)
        next(rest, stage.state)
      }
      if (calm() || stage.ms === 0) return arrive()
      const began = performance.now()
      const tick = time => {
        const t = G.clamp((time - began) * pace / stage.ms, 0, 1)
        if (t >= 1) return arrive()
        draw(G.mix(from, stage.state, (stage.ease ?? ease)(t)))
        frame = requestAnimationFrame(tick)
      }
      frame = requestAnimationFrame(tick)
    }
    next(path, start)
    return () => cancelAnimationFrame(frame)
  }

  const controls = {
    range: (c, now, id) => h`<label class="range"><span>${c.label}</span><output>${shown(c, now)}</output><input type="range" id="${id}-${c.key}" data-key="${c.key}" min="${c.min}" max="${c.max}" step="${c.step ?? 1}" value="${now[c.key]}" aria-valuetext="${shown(c, now)}"></label>`,
    steps: (c, now) => {
      const here = Math.round(now[c.key]), last = c.names.length - 1
      const arrow = (by, name, sign, off) => h`<button type="button" class="arrow" data-add="${c.key}:${by}:0:${last}" aria-label="${name}"${off && h` disabled`}>${sign}</button>`
      return h`<div class="steps" role="group" aria-label="${c.label ?? 'Steps'}">${arrow(-1, 'Back', '\u2190', here <= 0)}<ol>${c.names.map((name, i) => h`<li><button type="button" data-pick="${c.key}:${i}"${i === here && h` aria-current="step"`}${i < here && h` data-past`}><i></i><span>${name}</span></button></li>`)}</ol>${arrow(1, 'Next', '\u2192', here >= last)}<strong aria-hidden="true">${c.names[here]}</strong></div>`
    },
    choice: (c, now) => h`<div class="choice" role="radiogroup" aria-label="${c.label}">${c.label && !c.quiet && h`<span>${c.label}</span>`}<div>${c.options.map(([value, name]) => h`<button type="button" role="radio" aria-checked="${String(now[c.key] === value)}" data-pick="${c.key}:${value}">${name}</button>`)}</div></div>`,
    switch: (c, now) => h`<button type="button" class="switch" role="switch" aria-checked="${String(!!now[c.key])}" data-flip="${c.key}"><i></i><span>${c.label}</span></button>`,
    count: (c, now) => h`<div class="count" role="group" aria-label="${c.label}"><span>${c.label}</span><button type="button" data-add="${c.key}:-1:${c.min}:${c.max}" aria-label="Fewer"${now[c.key] <= c.min && h` disabled`}>${'\u2212'}</button><output>${shown(c, now)}</output><button type="button" data-add="${c.key}:1:${c.min}:${c.max}" aria-label="More"${now[c.key] >= c.max && h` disabled`}>+</button></div>`,
    press: c => h`<button type="button" class="press" data-press="${c.name}"${c.off && h` disabled`}>${c.label}</button>`,
  }

  G.sign = ({ state, word, figure, note }) => h`<div class="sign" data-state="${state}">${G.loop(state, 34)}<div><strong>${word}</strong>${figure != null && h`<b>${figure}</b>`}</div>${note && h`<span>${note}</span>`}</div>`

  G.grid = ({ head, rows }) => h`<div class="grid"><table><thead><tr>${head.map(cell => h`<th scope="col">${cell}</th>`)}</tr></thead><tbody>${rows.map(([first, ...rest]) => h`<tr><th scope="row">${first}</th>${rest.map(cell => h`<td>${cell}</td>`)}</tr>`)}</tbody></table></div>`

  const rules = spec => (spec.rule ?? []).map(id => ({ id, ...G.rules?.[id] })).filter(rule => rule.html)
  const foot = spec => h`<div class="fig-foot">${rules(spec).map(rule => h`<details><summary>${/^\d/.test(rule.id) && `§${rule.id} `}${rule.title}</summary><div class="rule-text">${G.raw(rule.html)}</div></details>`)}${spec.table && h`<details><summary>Numbers</summary><div class="fig-table"></div></details>`}</div>`
  const shell = spec => h`<div class="fig-body"><div class="fig-draw"><svg role="group" xmlns="http://www.w3.org/2000/svg" font-family="Overpass, system-ui, sans-serif"></svg></div><div class="fig-side"><div class="fig-sign"></div><p class="say" aria-live="polite"></p><div class="fig-controls"></div><div class="tries"></div></div></div>${foot(spec)}`

  G.mount = (el, id) => {
    const spec = G.figures[id]
    if (!spec) throw new Error(`No figure called ${id}`)
    el.classList.add('fig')
    el.dataset.layout = spec.layout ?? 'wide'
    G.paint(el, shell(spec))
    const part = name => el.querySelector(`.${name}`)
    const svg = el.querySelector('svg')
    let now = { ...structuredClone(spec.state), ...G.states[id] }
    let seen = now, told = now, stop = () => {}, width = 0

    const view = () => ({ w: width, narrow: width < 560, wide: width >= 900, now: told, id })

    const draw = () => {
      if (!width) return
      const { h: high, body } = spec.draw(seen, view())
      const tall = Math.ceil(high)
      svg.setAttribute('width', width)
      svg.setAttribute('height', tall)
      svg.setAttribute('viewBox', `0 0 ${width} ${tall}`)
      G.paint(svg, h`${body}`)
    }

    const words = () => {
      const v = view()
      const said = spec.say?.(told, v) ?? ''
      svg.setAttribute('aria-label', plain(said))
      G.paint(part('say'), h`${said}`)
      const sign = spec.sign?.(told, v)
      G.paint(part('fig-sign'), sign ? G.sign(sign) : '')
      const list = [typeof spec.controls === 'function' ? spec.controls(told, v) : spec.controls].flat().filter(Boolean)
      G.paint(part('fig-controls'), h`${list.map(c => controls[c.kind](c, told, id))}`)
      for (const input of el.querySelectorAll('input[data-key]')) if (Number(input.value) !== told[input.dataset.key]) input.value = told[input.dataset.key]
      G.paint(part('tries'), h`${(spec.tries ?? []).map((t, i) => h`<button type="button" data-try="${i}" aria-pressed="${String(matches(t.set, told))}">${t.name}</button>`)}`)
      if (spec.table) G.paint(part('fig-table'), G.grid(spec.table(told, v)))
    }

    const travel = {
      begin: state => {
        told = state
        words()
      },
      draw: state => {
        seen = state
        draw()
      },
    }

    const go = change => {
      if (!change) return
      const path = stages(change, now)
      now = path.at(-1).state
      G.states[id] = now
      stop()
      stop = ride(path, seen, travel)
    }

    const choose = (key, value) => go(spec.pick?.[key]?.(now, value, view()) ?? { [key]: value })
    const typed = (key, value) => typeof now[key] === 'number' ? Number(value) : value

    const acts = {
      try: i => go({ set: spec.tries[i].set, ms: spec.tries[i].ms ?? 600 }),
      pick: text => {
        const [key, value] = split(text)
        choose(key, typed(key, value))
      },
      flip: key => choose(key, !now[key]),
      add: text => {
        const [key, by, low, high] = text.split(':')
        choose(key, G.clamp(now[key] + Number(by), Number(low), Number(high)))
      },
      press: name => go(spec.press[name](now, view())),
      tap: text => {
        const [name, arg] = split(text)
        go(spec.tap[name](now, arg, view()))
      },
    }

    el.addEventListener('click', event => {
      const target = event.target.closest('[data-try],[data-pick],[data-flip],[data-add],[data-press],[data-tap]')
      if (!target || !el.contains(target)) return
      const act = Object.keys(acts).find(name => target.dataset[name] != null)
      acts[act](target.dataset[act])
    })

    el.addEventListener('input', event => {
      const { key } = event.target.dataset
      if (!key) return
      const change = spec.pick?.[key]?.(now, Number(event.target.value), view()) ?? { [key]: Number(event.target.value) }
      go(Array.isArray(change) || 'set' in change ? change : { set: change, ms: 0 })
    })

    svg.addEventListener('pointerdown', event => {
      const target = event.target.closest('[data-grab]')
      if (!target) return
      event.preventDefault()
      const [name, arg] = split(target.dataset.grab)
      const place = e => {
        const box = svg.getBoundingClientRect()
        return { x: (e.clientX - box.left) * width / box.width, y: (e.clientY - box.top) * width / box.width }
      }
      const from = place(event), began = now
      const drag = e => {
        const to = place(e)
        const change = spec.grab[name](now, { ...to, dx: to.x - from.x, dy: to.y - from.y, began }, arg, view())
        if (change) go({ set: change, ms: 0 })
      }
      const drop = e => {
        for (const kind of ['pointermove', 'pointerup', 'pointercancel']) svg.removeEventListener(kind, kind === 'pointermove' ? drag : drop)
        go(spec.drop?.[name]?.(now, { ...place(e), began }, arg, view()))
      }
      svg.setPointerCapture(event.pointerId)
      svg.addEventListener('pointermove', drag)
      svg.addEventListener('pointerup', drop)
      svg.addEventListener('pointercancel', drop)
    })

    const arrows = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }
    svg.addEventListener('keydown', event => {
      const target = event.target.closest('[data-grab],[data-tap]')
      if (target?.dataset.grab && arrows[event.key]) {
        event.preventDefault()
        const [name, arg] = split(target.dataset.grab)
        const [dx, dy] = arrows[event.key]
        const change = spec.nudge[name](now, { dx, dy, by: dx + dy }, arg, view())
        if (change) go({ set: change, ms: 0 })
      } else if (target?.dataset.tap && (event.key === 'Enter' || event.key === ' ')) {
        event.preventDefault()
        target.dispatchEvent(new MouseEvent('click', { bubbles: true }))
      }
    })

    new ResizeObserver(() => {
      const next = Math.floor(part('fig-draw')?.clientWidth ?? width)
      if (next === width) return
      width = next
      draw()
      words()
    }).observe(part('fig-draw'))

    if (spec.enter && globalThis.IntersectionObserver && !calm() && !G.states[id]) {
      svg.style.visibility = 'hidden'
      const watch = new IntersectionObserver(([entry]) => {
        svg.style.visibility = ''
        if (!entry.isIntersecting) return
        watch.disconnect()
        if (!G.states[id]) go(spec.enter(now, view()))
      }, { threshold: 0.6 })
      watch.observe(part('fig-draw'))
    }

    words()
    return { go, redraw: () => { draw(); words() }, get now() { return now } }
  }

  const bare = draw => {
    G.bare = true
    try { return String(h`${draw()}`) } finally { G.bare = false }
  }

  G.peek = (svg, id, { w = 760, box, ended = false }) => {
    const spec = G.figures[id], first = { ...spec.state }, v = { w, narrow: w < 560, wide: w >= 900, id }
    const path = stages(spec.enter(first, { ...v, now: first }), first)
    let now = path.at(-1).state, busy = false
    const draw = state => G.paint(svg, bare(() => spec.draw(state, { ...v, now }).body))
    svg.setAttribute('viewBox', box.join(' '))
    draw(ended || calm() ? now : path[0].state)
    return () => {
      if (busy) return
      busy = true
      ride(path, first, { begin: state => { now = state }, draw, done: () => { busy = false }, pace: 2 })
    }
  }

  G.still = (id, { w = 880, set = {} } = {}) => {
    const spec = G.figures[id]
    const now = { ...spec.state, ...set }
    const v = { w, narrow: w < 560, wide: w >= 900, now, id }
    const { h: high, body } = spec.draw(now, v)
    return { high: Math.ceil(high), body: String(h`${body}`), say: plain(spec.say?.(now, v) ?? ''), sign: spec.sign?.(now, v) }
  }
}
