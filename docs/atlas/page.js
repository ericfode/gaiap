{
  const { G } = globalThis
  const { h } = G
  const root = document.documentElement
  const main = document.querySelector('main')
  const calm = matchMedia('(prefers-reduced-motion: reduce)')
  const lineOf = Object.fromEntries(G.lines.flatMap(line => line.stops.map(id => [id, line])))
  const order = G.lines.flatMap(line => line.stops)
  const claim = id => G.figures[id].claim

  const film = h`<section class="film"><video id="film" poster="film/poster.jpg" preload="none" playsinline><source src="film/film.mp4" type="video/mp4"><track kind="captions" src="film/captions.vtt" srclang="en" label="English"></video><button type="button" class="play" data-play><svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="20" fill="none" stroke="currentColor" stroke-width="6"/><path d="M19 14.500 35 24 19 33.500Z" fill="currentColor"/></svg><strong>Where did every credit go?</strong><span>A film in 1:40, with sound</span></button></section>`

  const rail = line => h`<section class="rail" data-tone="${line.tone}"><h3>${line.name}</h3><ol>${line.stops.map(id => h`<li><a href="#${id}"><i></i>${claim(id)}</a></li>`)}</ol></section>`

  const lead = h`<section class="lead"><h1>${claim('push')}</h1><p>Lantern is an invented faction. This is its week: ${G.lantern.ships} ships, eight jobs.</p><div data-figure="push"></div></section>`

  const home = () => h`<div class="view home">${lead}${film}<section class="how"><h2>How is each number decided?</h2><div class="rails">${G.lines.filter(line => !line.jobs).map(rail)}</div></section></div>`

  const strip = (line, here) => h`<nav class="strip" data-tone="${line.tone}" aria-label="${line.name}"><strong>${line.name}</strong><ol>${line.stops.map(id => h`<li><a href="#${id}" aria-label="${claim(id)}" data-tip="${claim(id)}"${id === here && h` aria-current="page"`}><i></i></a></li>`)}</ol></nav>`

  const jobOf = id => G.lantern.jobs.find(job => `job-${job.id}` === id)
  const week = here => {
    const net = job => job.back - job.out - job.wrecks, most = Math.max(...G.lantern.jobs.map(job => Math.abs(net(job))))
    return h`<nav class="week" aria-label="Every job"><a class="back" href="#">The week</a><ol>${lineOf[here].stops.map(id => {
      const job = jobOf(id), high = Math.max(3, Math.abs(net(job)) / most * 30)
      return h`<li><a href="#${id}" aria-label="${job.name}, ${G.cr(G.snap(net(job), 100), { sign: true })}"${id === here && h` aria-current="page"`}><i${net(job) < 0 && h` data-down`}><b style="height:${high}px"></b></i><span>${job.name}</span></a></li>`
    })}</ol></nav>`
  }

  const onward = id => {
    const next = order[order.indexOf(id) + 1]
    if (lineOf[id].jobs && lineOf[next] !== lineOf[id]) return h`<a class="next" href="#"><span>That was the last job</span><strong>Back to the week</strong></a>`
    if (!next) return h`<a class="next" href="#"><span>End of the line</span><strong>Back to every question</strong></a>`
    const same = lineOf[next] === lineOf[id]
    return h`<a class="next" href="#${next}"><span>${same ? lineOf[id].jobs ? 'Next job' : 'Next stop' : `Change here: ${lineOf[next].name}`}</span><strong>${claim(next)}</strong></a>`
  }

  const stop = id => h`<div class="view stop">${lineOf[id].jobs ? week(id) : strip(lineOf[id], id)}<h1>${claim(id)}</h1><div data-figure="${id}"></div>${onward(id)}</div>`

  const wanted = () => decodeURIComponent(location.hash.slice(1))
  const show = id => {
    const known = id in lineOf
    main.innerHTML = String(known ? stop(id) : home())
    document.title = known ? `${claim(id)} · GAIAP` : 'GAIAP in pictures'
    for (const el of main.querySelectorAll('[data-figure]')) G.mount(el, el.dataset.figure)
    scrollTo(0, 0)
  }

  const travel = () => {
    const id = wanted()
    if (!document.startViewTransition || calm.matches) return show(id)
    document.startViewTransition(() => show(id))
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

  addEventListener('hashchange', travel)
  G.tips()
  show(wanted())
  root.dataset.ready = ''
}
