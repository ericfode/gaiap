{
  const { G } = globalThis
  const { h } = G
  const root = document.documentElement
  const main = document.querySelector('main')
  const calm = matchMedia('(prefers-reduced-motion: reduce)')
  const lineOf = Object.fromEntries(G.lines.flatMap(line => line.stops.map(id => [id, line])))
  const order = G.lines.flatMap(line => line.stops)
  const doorOf = Object.fromEntries(G.doors.map(door => [door.id, door]))
  const claim = id => G.figures[id].claim

  const film = h`<section class="film"><video id="film" poster="film/poster.jpg" preload="none" playsinline><source src="film/film.mp4" type="video/mp4"><track kind="captions" src="film/captions.vtt" srclang="en" label="English"></video><button type="button" class="play" data-play><svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="20" fill="none" stroke="currentColor" stroke-width="6"/><path d="M19 14.500 35 24 19 33.500Z" fill="currentColor"/></svg><strong>Where did every credit go?</strong><span>A film in 1:40, with sound</span></button></section>`

  const rail = line => h`<section class="rail" data-tone="${line.tone}"><h3>${line.name}</h3><ol>${line.stops.map(id => h`<li><a href="#${id}"><i></i>${claim(id)}</a></li>`)}</ol></section>`

  const door = ({ id, asks, chip = G.figures[id].chip() }) => h`<li><a href="#${id}"><h3>${asks}</h3><svg data-peek="${id}" aria-hidden="true"></svg><p class="chip" data-state="${chip.state}">${G.loop(chip.state, 26)}<strong>${chip.figure}</strong><span>${chip.word}</span></p></a></li>`

  const doors = h`<section class="doors"><h2>What do I do next?</h2><ol>${G.doors.map(door)}</ol></section>`

  const lead = h`<section class="lead"><h1>${claim('push')}</h1><p>Lantern is an invented faction. This is its week: ${G.lantern.ships} ships, eight jobs.</p><div data-figure="push"></div></section>`

  const home = () => h`<div class="view home">${lead}${doors}${film}<section class="how"><h2>How is each number decided?</h2><div class="rails">${G.lines.filter(line => !line.jobs && !line.names).map(rail)}</div></section></div>`

  const strip = (line, here) => h`<nav class="strip" data-tone="${line.tone}"${line.names && h` data-named`} aria-label="${line.name}"><a class="back" href="#">${line.name}</a><ol>${line.stops.map((id, i) => h`<li><a href="#${id}" aria-label="${claim(id)}" data-tip="${claim(id)}"${id === here && h` aria-current="page"`}><i></i>${line.names && h`<span>${line.names[i]}</span>`}</a></li>`)}</ol></nav>`

  const jobOf = id => G.lantern.jobs.find(job => `job-${job.id}` === id)
  const week = here => {
    const most = Math.max(...G.lantern.jobs.map(job => Math.abs(job.net)))
    return h`<nav class="week" aria-label="Every job"><a class="back" href="#">The week</a><ol>${lineOf[here].stops.map(id => {
      const job = jobOf(id), high = Math.max(3, Math.abs(job.net) / most * 30)
      return h`<li><a href="#${id}" aria-label="${job.name}, ${G.cr(G.snap(job.net, 100), { sign: true })}"${id === here && h` aria-current="page"`}><i${job.net < 0 && h` data-down`}><b style="height:${high}px"></b></i><span>${job.name}</span></a></li>`
    })}</ol></nav>`
  }

  const sign = (id, over, name) => h`<a class="next" href="#${id}"><span>${over}</span><strong>${name}</strong></a>`
  const onward = id => {
    const line = lineOf[id], next = order[order.indexOf(id) + 1], same = lineOf[next] === line
    if (line.jobs) return same ? sign(next, 'Next job', claim(next)) : sign('', 'That was the last job', 'Back to the week')
    if (line.names) return same ? sign(next, 'Next question', doorOf[next].asks) : sign('', 'That was the last question', 'Back to the week')
    if (!next) return sign('', 'End of the line', 'Back to every question')
    return sign(next, same ? 'Next stop' : `Change here: ${lineOf[next].name}`, claim(next))
  }

  const stop = id => h`<div class="view stop">${lineOf[id].jobs ? week(id) : strip(lineOf[id], id)}<h1>${claim(id)}</h1><div data-figure="${id}"></div>${onward(id)}</div>`

  const opened = new Set()
  const openDoors = () => {
    const plays = new Map([...main.querySelectorAll('[data-peek]')].map(svg => {
      const id = svg.dataset.peek
      return [svg, G.peek(svg, id, { ...doorOf[id], ended: opened.has(id) })]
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

  const wanted = () => decodeURIComponent(location.hash.slice(1))
  let here = '', left = 0
  const show = id => {
    here = id in lineOf ? id : ''
    main.innerHTML = String(here ? stop(here) : home())
    document.title = here ? `${claim(here)} · GAIAP` : 'GAIAP in pictures'
    for (const el of main.querySelectorAll('[data-figure]')) G.mount(el, el.dataset.figure)
    openDoors()
    scrollTo(0, here ? 0 : left)
  }

  const pictureOf = id => main.querySelector(`[data-peek="${id}"]`) ?? main.querySelector(`.stop [data-figure="${id}"] svg`)
  const grow = id => pictureOf(id)?.style.setProperty('view-transition-name', 'picture')
  const travel = () => {
    const id = wanted(), shared = here && id in lineOf ? null : here || id
    if (!here) left = scrollY
    if (!document.startViewTransition || calm.matches) return show(id)
    if (shared) grow(shared)
    document.startViewTransition(() => {
      show(id)
      if (shared) grow(shared)
    }).finished.finally(() => pictureOf(shared)?.style.removeProperty('view-transition-name'))
  }

  main.addEventListener('click', event => {
    const button = event.target.closest('[data-play]')
    if (!button) return
    const video = document.getElementById('film')
    button.hidden = true
    video.controls = true
    video.play()
    video.focus()
    video.addEventListener('ended', () => {
      video.controls = false
      video.load()
      button.hidden = false
    }, { once: true })
  })

  history.scrollRestoration = 'manual'
  addEventListener('hashchange', travel)
  G.tips()
  show(wanted())
  root.dataset.ready = ''
}
