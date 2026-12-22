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
    [102, 'Close two, send the ships'],
    [112.3, 'Keep, then build'],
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
  const desk = h`<div class="desk" hidden>${button('run', 'Pause', icons.stand)}<div class="way"><input type="range" min="0" max="${length}" step="0.01" value="0" aria-label="Time in the film">${stops.map(([from]) => h`<i style="--at:${from / length}"></i>`)}</div><p class="now"></p>${button('words', 'Hide the words', icons.words)}${button('sound', 'Sound off', icons.loud)}${button('full', 'Whole screen', icons.full)}</div>`

  G.filmBox = h`<section class="film"><div class="screen"><video id="film" poster="film/poster.jpg" preload="none" playsinline><source src="film/film.mp4" type="video/mp4"></video><p class="hint">Drag to look around</p></div><p class="said" aria-hidden="true"></p>${desk}<button type="button" class="play" data-act="start"><svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="20" fill="none" stroke="currentColor" stroke-width="6"/><path d="M19 14.500 35 24 19 33.500Z" fill="currentColor"/></svg><strong>Where did every credit go, and where to next?</strong><span>A film in ${clock(length)}, with sound</span></button></section>`

  const hard = [43, 92.6, 104.9]
  const enough = 10
  const ways = [[1920, 4], [1920, 2], [1280, 4], [1280, 2], [960, 2]]

  const priceOf = (film, gl, samples) => {
    const one = new Uint8Array(4)
    const prices = [hard[0], ...hard].map(t => {
      const began = performance.now()
      film.draw(t, { samples })
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one)
      return performance.now() - began
    })
    return Math.max(...prices.slice(1))
  }

  const close = canvas => {
    canvas.getContext('webgl2')?.getExtension('WEBGL_lose_context')?.loseContext()
    canvas.remove()
  }

  const openLive = async (screen, most) => {
    const { openFilm } = await import('../film/source/film.js')
    const sizes = [...new Set(ways.map(([wide]) => Math.min(wide, most)))]
    for (const wide of sizes) {
      const canvas = document.createElement('canvas'), size = { width: wide, height: Math.round(wide * 9 / 16) }
      canvas.setAttribute('aria-hidden', 'true')
      screen.querySelector('video').after(canvas)
      const film = await openFilm(canvas, size), gl = canvas.getContext('webgl2')
      const samples = ways.filter(([w]) => Math.min(w, most) === wide).map(([, n]) => n).find(n => priceOf(film, gl, n) < enough)
      if (samples) return { canvas, film, samples }
      close(canvas)
    }
    return null
  }

  G.play = box => {
    const video = box.querySelector('video'), screen = box.querySelector('.screen'), table = box.querySelector('.desk')
    const range = table.querySelector('input'), now = table.querySelector('.now'), said = box.querySelector('.said'), start = box.querySelector('.play')
    const act = name => table.querySelector(`[data-act="${name}"]`)
    const track = video.addTextTrack('captions', 'English', 'en')
    cues.forEach(([from, to, text]) => track.addCue(new VTTCue(from, to, text)))
    track.mode = 'hidden'
    let live, words = true, idle, frame = 0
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

    const tell = () => {
      const t = video.currentTime, [, name] = stopAt(t)
      range.value = t
      range.style.setProperty('--done', t / length)
      range.setAttribute('aria-valuetext', `${clock(t)}, ${name}`)
      now.innerHTML = String(h`<b>${clock(t)}</b><span>${name}</span>`)
    }

    const say = () => {
      const text = [...track.activeCues ?? []].map(cue => cue.text).join('\n')
      said.textContent = words ? text : ''
    }

    const paint = (samples = live.samples) => live.film.draw(Math.min(at, length - 0.02), { samples, lean })

    const giveUp = () => {
      close(live.canvas)
      live = null
      delete box.dataset.live
    }

    const step = moment => {
      frame = 0
      if (!box.isConnected) return live && giveUp()
      const gap = moment - last
      last = moment
      const real = video.currentTime
      at += gap / 1000
      at = Math.abs(at - real) > 0.12 ? real : at + (real - at) * 0.04
      if (!held) lean = lean.map(x => Math.abs(x) < 0.02 ? 0 : x * Math.exp(-gap / 420))
      tell()
      if (live) {
        paint()
        if (gap < 250) late += ((gap > 27 ? 1 : 0) - late) * 0.015
        if (late > 0.35) {
          late = 0
          if (live.samples > 1) live.samples /= 2
          else giveUp()
        }
      }
      if (!video.paused) go()
    }
    const go = () => {
      frame ||= requestAnimationFrame(step)
    }
    const still = () => {
      at = video.currentTime
      tell()
      if (live && video.paused) paint(8)
    }

    const brighten = async () => {
      if (live !== undefined) return
      live = null
      const most = Math.round(Math.min(screen.clientWidth, screen.clientHeight * 16 / 9) * devicePixelRatio)
      live = await openLive(screen, most).catch(() => null)
      if (!live) return
      still()
      requestAnimationFrame(() => {
        box.dataset.live = ''
      })
    }

    const run = () => video.paused ? video.play() : video.pause()
    const jump = t => {
      video.currentTime = t
    }
    const acts = {
      start() {
        start.hidden = true
        table.hidden = false
        box.dataset.on = ''
        video.play()
        act('run').focus({ preventScroll: true })
        box.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
        wake()
        brighten()
      },
      run,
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

    box.addEventListener('click', event => acts[event.target.closest('[data-act]')?.dataset.act]?.())
    box.addEventListener('pointermove', wake)
    box.addEventListener('focusin', wake)
    const steps = { ArrowLeft: -5, ArrowDown: -5, ArrowRight: 5, ArrowUp: 5 }
    box.addEventListener('keydown', event => {
      const by = event.target === range && steps[event.key]
      if (!by && (event.key !== ' ' || event.target.closest('button'))) return
      event.preventDefault()
      by ? jump(G.clamp(video.currentTime + by, 0, length - 0.1)) : run()
    })

    range.addEventListener('input', () => {
      const t = Number(range.value), near = stops.find(([from]) => Math.abs(from - t) < 1.1)
      jump(near && range.matches(':active') ? near[0] : t)
      tell()
    })

    screen.addEventListener('pointerdown', event => {
      if (!start.hidden || event.button) return
      held = { x: event.clientX, y: event.clientY, from: lean, moved: false }
      screen.setPointerCapture(event.pointerId)
    })
    screen.addEventListener('pointermove', event => {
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
    screen.addEventListener('pointerup', release)
    screen.addEventListener('pointercancel', () => {
      held = null
    })

    track.addEventListener('cuechange', say)
    video.addEventListener('play', () => {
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
    video.addEventListener('seeked', still)
    video.addEventListener('ended', () => {
      delete box.dataset.on
      table.hidden = true
      start.hidden = false
      start.focus({ preventScroll: true })
      lean = [0, 0]
      jump(0)
      if (document.fullscreenElement === box) document.exitFullscreen()
    })
  }
}
