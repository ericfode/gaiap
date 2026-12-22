{
  const { G } = globalThis
  const { h } = G
  const L = G.lantern
  const root = document.documentElement
  const main = document.querySelector('main')
  const calm = matchMedia('(prefers-reduced-motion: reduce)')
  const lineOf = Object.fromEntries(G.lines.flatMap(line => line.stops.map(id => [id, line])))
  const route = G.lines.flatMap(line => line.stops)
  const claim = id => G.figures[id].claim
  const jobOf = id => L.jobs.find(job => `job-${job.id}` === id)

  const orders = G.orders.map(id => ({ id, ...G.figures[id].order() })).toSorted((a, b) => Boolean(b.due) - Boolean(a.due) || b.gain - a.gain)
  const most = Math.max(...orders.map(one => one.gain)), due = orders.filter(one => one.due)
  const cards = [...orders, ...G.checks]
  const cardOf = Object.fromEntries(cards.map(card => [card.id, card]))
  const asks = id => cardOf[id].does ?? cardOf[id].asks

  const peek = id => h`<svg data-peek="${id}" aria-hidden="true"></svg>`
  const whole = money => G.num(Math.round(money / 100), { sign: true }), plan = G.num(L.pushed / 100)
  const order = ({ id, does, why, gain, each, sure, counted }) => h`<li style="--share:${(gain / most).toFixed(4)}"${!sure && h` data-maybe`}><a href="#${id}"><h3>${does}</h3><p class="gain"><strong>${whole(gain)}</strong><span>${each}, ${counted ? 'already in' : 'on top of'} the ${plan}</span><i></i></p><p>${why}</p></a></li>`
  const check = ({ id, asks, chip = G.figures[id].chip() }) => h`<li><a href="#${id}"><h3>${asks}</h3>${peek(id)}<p class="chip" data-state="${chip.state}">${G.loop(chip.state, 26)}<strong>${chip.figure}</strong><span>${chip.word}</span></p></a></li>`
  const rail = line => h`<section class="rail" data-tone="${line.tone}"><h3>${line.name}</h3><ol>${line.stops.map(id => h`<li><a href="#${id}"><i></i>${claim(id)}</a></li>`)}</ol></section>`

  const lead = h`<section class="lead"><h1>${claim('push')}</h1><p>GAIAP is an accounting standard for factions in SpaceMolt. This is a week of ${L.name}, an invented faction. <a href="#film">Watch the film</a> or <a href="#yours">open your own books</a>.</p><div data-figure="push"></div></section>`
  const list = h`<section class="orders" id="orders"><h2>${G.capital(G.word(orders.length))} orders: ${G.word(due.length)} ${due[0].due}, then biggest first</h2><ol>${orders.map(order)}</ol></section>`
  const checks = h`<section class="checks"><h2>${G.capital(G.word(G.checks.length))} checks before you push</h2><ol>${G.checks.map(check)}</ol></section>`
  const how = () => h`<details class="how" id="rules"${innerWidth > 640 && h` open`}><summary><h2>How is each number decided?</h2></summary><div class="rails">${G.lines.filter(line => !line.jobs && !line.names).map(rail)}</div></details>`
  const home = () => h`<div class="view home">${lead}${list}${checks}${G.filmBox}${G.yours.html()}${how()}</div>`

  const nameOf = id => jobOf(id)?.name ?? lineOf[id]?.names?.[lineOf[id].stops.indexOf(id)] ?? 'The week'
  const back = (line, from) => {
    const near = from && (lineOf[from].jobs || lineOf[from].names) && (line.jobs || line.names)
    return h`<a class="back" href="#${near ? from : ''}">${near ? nameOf(from) : line.names || line.jobs ? 'The week' : line.name}</a>`
  }
  const strip = (line, here, from) => h`<nav class="strip" data-tone="${line.tone}"${line.names && h` data-named`} aria-label="${line.name}">${back(line, from)}<ol>${line.stops.map((id, i) => h`<li><a href="#${id}" aria-label="${line.names ? `${line.names[i]}: ` : ''}${claim(id)}" data-tip="${claim(id)}"${id === here && h` aria-current="page"`}><i></i>${line.names && h`<span>${line.names[i]}</span>`}</a></li>`)}</ol></nav>`
  const week = (line, here, from) => {
    const most = Math.max(...L.jobs.map(job => Math.abs(job.net)))
    return h`<nav class="week" aria-label="Every job">${back(line, from)}<ol>${line.stops.map(id => {
      const job = jobOf(id), high = Math.max(3, Math.abs(job.net) / most * 30)
      return h`<li><a href="#${id}" aria-label="${job.name}, ${G.cr(G.snap(job.net, 100), { sign: true })}"${id === here && h` aria-current="page"`}><i${job.net < 0 && h` data-down`}><b style="height:${high}px"></b></i><span>${job.name}</span></a></li>`
    })}</ol></nav>`
  }

  const sign = (id, over, name) => h`<a class="next" href="#${id}"><span>${over}</span><strong>${name}</strong></a>`
  const onward = id => {
    const line = lineOf[id], card = cards.indexOf(cardOf[id]), then = cards[card + 1]
    if (card >= 0) return then ? sign(then.id, then.does ? 'Next order' : 'Next check', asks(then.id)) : sign('', 'That was the last check', 'Back to the week')
    const next = route[route.indexOf(id) + 1], same = lineOf[next] === line
    if (line.jobs) return sign(next, 'Next job', claim(next))
    if (!next) return sign('rules', 'End of the line', 'Back to every rule')
    return sign(next, same ? 'Next stop' : `Change here: ${lineOf[next].name}`, claim(next))
  }

  const whose = id => {
    const job = jobOf(id)
    return h`<p class="whose">${L.name} is an invented faction${job ? `. ${job.ships} of its ${L.ships} ships fly ${job.name}` : ` with ${L.ships} ships`}.</p>`
  }
  const stop = (id, from) => {
    const line = lineOf[id], ours = line.jobs || line.names
    return h`<div class="view stop">${(line.jobs ? week : strip)(line, id, from)}<h1>${claim(id)}</h1>${ours ? whose(id) : h`<p class="whose">A small example with invented numbers. The exact rule stands below the picture.</p>`}<div data-figure="${id}"></div>${onward(id)}</div>`
  }

  const opened = new Set()
  const openCards = () => {
    const plays = new Map([...main.querySelectorAll('[data-peek]')].map(svg => {
      const id = svg.dataset.peek
      return [svg, G.peek(svg, id, { ...cardOf[id], ended: opened.has(id) })]
    }))
    if (calm.matches || !plays.size) return
    const watch = new IntersectionObserver(entries => entries.filter(entry => entry.isIntersecting).forEach(({ target }, i) => {
      watch.unobserve(target)
      opened.add(target.dataset.peek)
      setTimeout(plays.get(target), i * 240)
    }), { threshold: 0.7 })
    for (const [svg, play] of plays) {
      if (!opened.has(svg.dataset.peek)) watch.observe(svg)
      svg.closest('a').addEventListener('pointerenter', event => event.pointerType === 'mouse' && opened.has(svg.dataset.peek) && play())
    }
  }

  const places = ['orders', 'film', 'yours', 'rules']
  const wanted = () => decodeURIComponent(location.hash.slice(1))
  let here = '', left = 0
  const cardTo = id => main.querySelector(`[href="#${id}"]`) ?? main.querySelector(`[data-tap="open:${id.replace(/^job-/, '')}"]`)
  const heading = () => {
    const title = main.querySelector('h1')
    title.tabIndex = -1
    return title
  }
  const arrive = place => {
    const spot = document.getElementById(place)
    if (spot.matches('details')) spot.open = true
    spot.scrollIntoView()
    spot.tabIndex = -1
    spot.focus({ preventScroll: true })
  }
  const show = (id, moved) => {
    const before = here
    here = id in lineOf ? id : ''
    main.innerHTML = String(here ? stop(here, before) : home())
    G.center(main.querySelector('.week [aria-current]'))
    document.title = here ? `${claim(here)} · GAIAP` : 'GAIAP in pictures'
    const figures = Object.fromEntries([...main.querySelectorAll('[data-figure]')].map(el => [el.dataset.figure, G.mount(el, el.dataset.figure)]))
    if (figures.own) G.yours.open(main.querySelector('.yours'), figures.own)
    openCards()
    main.querySelectorAll('.film').forEach(G.play)
    if (places.includes(id)) return arrive(id)
    scrollTo(0, here ? 0 : left)
    if (!moved) return
    const next = here ? heading() : cardTo(before) ?? heading()
    next.focus({ preventScroll: true })
  }

  const pictureOf = id => main.querySelector(`[data-peek="${id}"]`) ?? main.querySelector(`.stop [data-figure="${id}"] svg`)
  const grow = id => pictureOf(id)?.style.setProperty('view-transition-name', 'picture')
  const travel = () => {
    const id = wanted(), shared = here && id in lineOf ? null : here || id
    if (!here && places.includes(id)) return arrive(id)
    if (!here) left = scrollY
    if (!document.startViewTransition || calm.matches) return show(id, true)
    if (shared) grow(shared)
    const passage = document.startViewTransition(() => {
      show(id, true)
      if (shared) grow(shared)
    })
    passage.ready.catch(() => {})
    passage.finished.finally(() => pictureOf(shared)?.style.removeProperty('view-transition-name'))
  }

  const skip = document.createElement('button')
  Object.assign(skip, { type: 'button', className: 'skip', textContent: 'Skip to the picture' })
  skip.addEventListener('click', () => heading().focus())
  document.body.prepend(skip)

  history.scrollRestoration = 'manual'
  addEventListener('hashchange', travel)
  G.tips()
  G.answers()
  show(wanted())
  root.dataset.ready = ''
}
