{
  const { G } = globalThis
  const { h } = G

  const { length, words: cues } = G.film
  const stops = [
    [0, 'One glass of water'],
    [33.4, 'Hundreds of pilots'],
    [47.2, 'One rule'],
    [70.1, 'Where it went'],
    [87.7, 'Every job'],
    [101.7, 'Close two, send the ships'],
    [112.8, 'Keep, then build'],
    [117.3, 'Four questions'],
  ]
  const stopAt = t => stops.findLast(([from]) => t >= from) ?? stops[0]
  const clock = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`

  const icon = body => h`<svg viewBox="0 0 28 28" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="3.4">${G.raw(body)}</svg>`
  const icons = {
    stand: icon('<path d="M9 5V23M19 5V23" stroke-width="5.5"/>'),
    run: icon('<path d="M8 4.500 23 14 8 23.500Z" fill="currentColor" stroke="none"/>'),
    loud: icon('<path d="M3 10.500H8L14 5V23L8 17.500H3Z" fill="currentColor" stroke="none"/><path d="M18 9.500C20.700 12 20.700 16 18 18.500M21.500 6C26 10.300 26 17.700 21.500 22"/>'),
    mute: icon('<path d="M3 10.500H8L14 5V23L8 17.500H3Z" fill="currentColor" stroke="none"/><path d="M18 10.500 25 17.500M25 10.500 18 17.500"/>'),
    words: icon('<path d="M3 5H25V21H15L9 26V21H3Z"/><path d="M8 11H20M8 15.500H16" stroke-width="2.6"/>'),
    full: icon('<path d="M4 11V4H11M17 4H24V11M24 17V24H17M11 24H4V17"/>'),
  }

  const button = (act, name, body) => h`<button type="button" data-act="${act}" aria-label="${name}">${body}</button>`
  const dot = ([from, name]) => h`<button type="button" class="dot" data-act="go" data-from="${from}" style="--at:${String(from / length)}"><span>${name}</span></button>`
  const desk = h`<div class="desk" hidden><p class="said" aria-hidden="true"></p><p class="turn" aria-hidden="true">Reads best sideways or full screen</p>${button('run', 'Pause', icons.stand)}<div class="way"><input type="range" min="0" max="${length}" step="0.01" value="0" aria-label="Time in the film">${stops.map(dot)}</div><p class="now"></p>${button('words', 'Hide the words', icons.words)}${button('sound', 'Sound off', icons.loud)}${button('full', 'Whole screen', icons.full)}</div>`
  const doors = h`<nav class="doors" aria-label="After the film" hidden><a href="#yours">Open your own books</a><a href="#orders">See the ${G.word(G.orders.length)} orders</a><button type="button" data-act="start">Watch again</button></nav>`

  G.filmBox = h`<section class="film" id="film"><div class="screen"><video poster="film/poster.jpg" preload="none" playsinline><source src="film/film.mp4" type="video/mp4"></video><p class="hint" aria-hidden="true">Drag to look around</p></div>${doors}${desk}<button type="button" class="play" data-act="start"><svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="20" fill="none" stroke="currentColor" stroke-width="6"/><path d="M19 14.500 35 24 19 33.500Z" fill="currentColor"/></svg><strong>Where did every credit go, and where to next?</strong><span>A film in ${clock(length)}, with sound</span></button></section><details class="spoken"><summary>Read what the film says</summary><p>${cues.map(([, , text]) => text.replace(/\n/g, ' ')).join(' ')}</p></details>`

  const harder = [36.5, 81.5, 105.9, 43, 49.2]
  const enough = 12
  const ways = [[1920, 4], [1920, 2], [1280, 4], [1280, 2], [960, 2]]

  const breath = () => new Promise(done => setTimeout(done))
  const quickEnough = async (film, gl, samples) => {
    const one = new Uint8Array(4)
    const cost = t => {
      const began = performance.now()
      film.draw(t, { samples, most: 6 })
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one)
      return performance.now() - began
    }
    for (const t of harder) {
      await breath()
      if (Math.min(cost(t), cost(t)) > enough) return false
    }
    return true
  }

  const close = canvas => {
    canvas.getContext('webgl2')?.getExtension('WEBGL_lose_context')?.loseContext()
    canvas.remove()
  }

  const drawn = () => {
    const probe = document.createElement('canvas'), gl = probe.getContext('webgl2', { failIfMajorPerformanceCaveat: true })
    gl?.getExtension('WEBGL_lose_context')?.loseContext()
    return Boolean(gl)
  }

  const openLive = async after => {
    if (!drawn()) return null
    const [{ openFilm }, { alike }] = await Promise.all([import('../film/source/film.js'), import('../film/source/likeness.js')])
    const canvas = document.createElement('canvas'), film = await openFilm(canvas, { width: 320, height: 180 })
    const gl = canvas.getContext('webgl2'), most = Math.round(Math.max(screen.width, screen.height) * devicePixelRatio)
    const live = {
      canvas,
      way: 0,
      fit() {
        const wide = Math.min(ways[live.way][0], most)
        if (film.size.width !== wide) film.fit(wide, Math.round(wide * 9 / 16))
      },
      draw: (t, { samples = ways[live.way][1], ...look }) => film.draw(t, { samples, most: Math.max(6, samples), ...look }),
    }
    canvas.setAttribute('aria-hidden', 'true')
    const able = await quickEnough(film, gl, 1) && alike(film)
    for (; able && live.way < ways.length; live.way++) {
      live.fit()
      if (!await quickEnough(film, gl, ways[live.way][1])) continue
      after.after(canvas)
      return live
    }
    close(canvas)
    return null
  }

  G.play = box => {
    const video = box.querySelector('video'), stage = box.querySelector('.screen'), table = box.querySelector('.desk')
    const range = table.querySelector('input'), now = table.querySelector('.now'), said = box.querySelector('.said'), start = box.querySelector('.play')
    const doors = box.querySelector('.doors'), yours = doors.querySelector('[href="#yours"]'), dots = [...table.querySelectorAll('.dot')]
    const act = name => table.querySelector(`[data-act="${name}"]`)
    const track = video.addTextTrack('captions', 'English', 'en')
    cues.forEach(([from, to, text]) => track.addCue(new VTTCue(from, to, text)))
    track.mode = 'hidden'
    let live, words = true, byKeys = false, idle, frame = 0
    let at = 0, last = 0, late = 0, lean = [0, 0], held = null

    const label = (name, text, body) => {
      act(name).setAttribute('aria-label', text)
      if (body) act(name).innerHTML = String(body)
    }

    const wake = () => {
      box.dataset.awake = ''
      clearTimeout(idle)
      idle = setTimeout(() => !video.paused && !held && delete box.dataset.awake, 2600)
    }

    const tell = settled => {
      const t = video.currentTime, [, name] = stopAt(t), text = `${clock(t)}, ${name}`
      range.value = t
      range.style.setProperty('--done', t / length)
      if ((settled || range !== document.activeElement) && range.getAttribute('aria-valuetext') !== text) range.setAttribute('aria-valuetext', text)
      now.innerHTML = String(h`<b>${clock(t)}</b><span>${name}</span>`)
    }

    const say = () => {
      const text = [...track.activeCues ?? []].map(cue => cue.text).join('\n')
      said.textContent = words ? text : ''
      if (text) box.querySelector('.turn')?.remove()
    }

    const paint = samples => live.draw(Math.min(at, length - 0.02), { samples, lean, still: video.paused })

    const giveUp = () => {
      close(live.canvas)
      live = null
      delete box.dataset.live
    }
    const easier = () => {
      late = 0
      live.way++
      ways[live.way] ? live.fit() : giveUp()
    }

    const step = moment => {
      frame = 0
      if (!box.isConnected) return live && giveUp()
      const gap = moment - last
      last = moment
      const real = video.currentTime
      at += gap / 1000
      at = video.readyState < 3 || Math.abs(at - real) > 0.12 ? real : at + (real - at) * 0.04
      if (!held) lean = lean.map(x => Math.abs(x) < 0.02 ? 0 : x * Math.exp(-gap / 420))
      tell()
      if (live) {
        if (gap < 250) late += ((gap > 27 ? 1 : 0) - late) * 0.015
        if (late > 0.35) easier()
      }
      if (live) paint()
      if (!video.paused) go()
    }
    const go = () => {
      frame ||= requestAnimationFrame(step)
    }
    const still = () => {
      at = video.currentTime
      tell(true)
      if (live && video.paused) paint(8)
    }

    const brighten = async () => {
      if (live !== undefined) return
      live = null
      live = await openLive(video).catch(() => null)
      if (!live) return
      still()
      requestAnimationFrame(() => {
        box.dataset.live = ''
      })
    }

    const unplayed = () => {
      const spoken = box.nextElementSibling
      video.pause()
      table.hidden = true
      start.hidden = false
      start.querySelector('span').textContent = 'The film did not load here. What it says is written below.'
      delete box.dataset.on
      spoken.open = true
      spoken.querySelector('summary').focus({ preventScroll: true })
    }
    const play = () => video.play().catch(error => {
      if (error.name !== 'AbortError') throw error
    })
    video.querySelector('source').addEventListener('error', unplayed)
    const run = () => video.paused ? play() : video.pause()
    const jump = t => {
      video.currentTime = t
    }

    const openDoors = () => {
      yours.hidden = !document.getElementById('yours')
      doors.hidden = false
      if (byKeys && box.contains(document.activeElement)) doors.querySelector(':not([hidden])').focus({ preventScroll: true })
    }
    const shutDoors = () => {
      if (doors.contains(document.activeElement)) act('run').focus({ preventScroll: true })
      doors.hidden = true
    }

    const acts = {
      start(event) {
        byKeys = !event.detail
        if (video.networkState === video.NETWORK_NO_SOURCE) video.load()
        start.hidden = true
        table.hidden = false
        box.dataset.on = ''
        play()
        act('run').focus({ preventScroll: true })
        box.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
        wake()
        brighten()
      },
      run,
      go: (_, { dataset }) => jump(Number(dataset.from)),
      words() {
        words = !words
        act('words').toggleAttribute('data-off', !words)
        label('words', words ? 'Hide the words' : 'Show the words')
        say()
      },
      sound() {
        video.muted = !video.muted
        label('sound', video.muted ? 'Sound on' : 'Sound off', video.muted ? icons.mute : icons.loud)
      },
      full() {
        if (document.fullscreenElement) document.exitFullscreen()
        else if (box.requestFullscreen) box.requestFullscreen()
        else video.webkitEnterFullscreen?.()
      },
    }

    box.addEventListener('click', event => {
      const pressed = event.target.closest('[data-act]')
      acts[pressed?.dataset.act]?.(event, pressed)
    })
    doors.addEventListener('click', event => {
      const door = event.target.closest('a')
      if (!door || !document.fullscreenElement) return
      event.preventDefault()
      document.exitFullscreen().then(() => door.click())
    })
    box.addEventListener('pointermove', wake)
    box.addEventListener('focusin', wake)
    const steps = { ArrowLeft: -5, ArrowDown: -5, ArrowRight: 5, ArrowUp: 5 }
    box.addEventListener('keydown', event => {
      const by = event.target === range && steps[event.key]
      if (!by && (event.key !== ' ' || event.target.closest('a, button'))) return
      event.preventDefault()
      by ? jump(G.clamp(video.currentTime + by, 0, length - 0.1)) : run()
    })

    const showName = stop => dots.forEach((dot, i) => dot.toggleAttribute('data-near', stops[i] === stop))
    const under = x => {
      const { left, width } = range.getBoundingClientRect()
      return stopAt((x - left - 14) / (width - 28) * length)
    }
    range.addEventListener('pointermove', event => showName(under(event.clientX)))
    range.addEventListener('pointerleave', () => showName())
    range.addEventListener('input', () => {
      const t = Number(range.value), near = stops.find(([from]) => Math.abs(from - t) < 1.1)
      jump(near && range.matches(':active') ? near[0] : t)
      tell()
    })

    stage.addEventListener('pointerdown', event => {
      if (!start.hidden || event.button) return
      held = { x: event.clientX, y: event.clientY, from: lean, moved: false }
      stage.setPointerCapture(event.pointerId)
    })
    stage.addEventListener('pointermove', event => {
      if (!held) return
      const x = event.clientX - held.x, y = event.clientY - held.y
      held.moved ||= Math.hypot(x, y) > 6
      if (!live || !held.moved) return
      box.dataset.turned = ''
      const soft = (value, most) => most * Math.tanh(value / most)
      lean = [soft(held.from[0] + x * 0.16, 70), soft(held.from[1] + y * 0.12, 24)]
      if (video.paused) paint(2)
    })
    const release = () => {
      if (!held) return
      if (!held.moved) run()
      else if (live && video.paused) paint(8)
      held = null
      wake()
    }
    stage.addEventListener('pointerup', release)
    stage.addEventListener('pointercancel', () => {
      held = null
    })

    track.addEventListener('cuechange', say)
    video.addEventListener('play', () => {
      shutDoors()
      label('run', 'Pause', icons.stand)
      last = performance.now()
      go()
      wake()
    })
    video.addEventListener('pause', () => {
      label('run', 'Play', icons.run)
      wake()
      still()
    })
    video.addEventListener('seeking', shutDoors)
    video.addEventListener('seeked', still)
    box.addEventListener('fullscreenchange', () => label('full', document.fullscreenElement === box ? 'Leave the whole screen' : 'Whole screen'))
    video.addEventListener('ended', openDoors)
  }
}
