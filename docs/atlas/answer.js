globalThis.G ??= {}
{
  const G = globalThis.G
  const h = G.h
  const gap = 12, widest = 480, finger = 24, near = 18
  const thin = globalThis.matchMedia?.('(max-width: 40em), (max-height: 30em)')
  let card, owner, held, spot, fresh = false, folded = false

  const roof = () => document.querySelector('.bar')?.getBoundingClientRect().bottom ?? 0
  const place = target => target.getBoundingClientRect()
  const read = fig => {
    const { top, bottom } = place(fig.querySelector('.sign') ?? fig.querySelector('.say'))
    return top >= roof() - gap && bottom <= innerHeight + gap
  }
  const shown = fig => {
    const { top, bottom } = place(fig.querySelector('.fig-draw'))
    return bottom > roof() + 5 * gap && top < innerHeight - 5 * gap
  }
  const wanted = fig => fig.isConnected && shown(fig) && !read(fig)
  const hide = () => {
    owner = spot = null
    card.hidden = true
  }
  const fold = () => {
    folded = true
    hide()
  }
  const settle = () => owner && !wanted(owner) && hide()

  const meets = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top
  const wider = ({ left, right, top, bottom }, by) => ({ left, right, top: top - by, bottom: bottom + by })
  const seats = (fig, wide, high) => {
    const top = Math.max(0, roof()), foot = innerHeight - high
    const box = (left, top) => ({ left, top, right: left + wide, bottom: top + high })
    if (thin?.matches) return [box(0, foot), box(0, top)]
    const { left, right } = place(fig)
    return [foot - gap, top + gap].flatMap(y => [box(left, y), box(right - wide, y)])
  }
  const things = (fig, words) => [
    ...[...fig.querySelectorAll('.fig-draw text')].filter(text => text.textContent.trim()).map(text => {
      const said = text.textContent.toLowerCase(), named = said.length > 3 && words.includes(said)
      return { box: named ? wider(place(text), near) : place(text), cost: named ? 12 : 1 }
    }),
    ...[...fig.querySelectorAll('[data-grab], input')].map(grip => ({ box: place(grip), cost: 40 })),
    ...(held ? [held.at, held.target.isConnected && place(held.target)].filter(Boolean).map(box => ({ box, cost: 400 })) : []),
  ]
  const choose = (fig, words) => {
    const { width, height } = place(card), all = seats(fig, width, height), list = things(fig, words)
    const costs = all.map(seat => G.sum(list, ({ box, cost }) => meets(seat, box) ? cost : 0)), best = costs.indexOf(Math.min(...costs))
    const stays = spot != null && all[spot] && (costs[spot] < 12 || costs[spot] <= costs[best] + 6)
    if (!stays) spot = best
    const { left, top, bottom } = all[spot], low = bottom > innerHeight - 2 * gap
    Object.assign(card.style, { left: `${left}px`, top: low ? 'auto' : `${top}px`, bottom: low ? `${innerHeight - bottom}px` : 'auto' })
  }

  const line = fig => {
    const sign = fig.querySelector('.sign'), word = sign?.dataset.brief ?? sign?.querySelector('strong')?.textContent, figure = sign?.querySelector('b')?.textContent
    return h`<div class="line" data-state="${sign?.dataset.state}">${sign && G.loop(sign.dataset.state, 20)}<strong>${word ?? fig.querySelector('.say').textContent}</strong>${figure && h`<b>${figure}</b>`}</div>`
  }
  const whole = (fig, topic) => {
    const [sign, say] = ['.fig-sign', '.say'].map(name => G.raw(fig.querySelector(name).innerHTML))
    return h`${topic && h`<strong>${topic}</strong>`}${sign}<p>${say}</p>`
  }

  G.answer = (fig, topic) => {
    if (!card || folded) return
    fresh = true
    if (!wanted(fig)) return owner === fig && hide()
    if (owner !== fig) spot = null
    owner = fig
    const small = Boolean(thin?.matches)
    card.toggleAttribute('data-thin', small)
    G.paint(card, small ? line(fig) : whole(fig, topic))
    for (const link of card.querySelectorAll('a, button')) link.tabIndex = -1
    card.style.width = `${small ? document.documentElement.clientWidth : Math.min(place(fig).width, widest)}px`
    card.hidden = false
    choose(fig, `${fig.querySelector('.fig-sign').textContent} ${fig.querySelector('.say').textContent}`.toLowerCase())
  }

  const touch = (target, x, y) => {
    folded = fresh = false
    held = { target: target.closest?.('[data-tap], [data-grab], button, input, a, summary') ?? target, at: { left: x - finger, right: x + finger, top: y - finger, bottom: y + finger } }
  }

  G.answers = () => {
    card = document.createElement('div')
    card.className = 'answer'
    card.hidden = true
    card.setAttribute('aria-hidden', 'true')
    document.body.append(card)
    card.addEventListener('click', fold)
    document.addEventListener('pointerdown', event => {
      if (card.contains(event.target)) return
      touch(event.target, event.clientX, event.clientY)
      if (owner && !owner.contains(event.target)) hide()
    }, true)
    document.addEventListener('pointermove', event => {
      if (held && event.buttons) held.at = { left: event.clientX - finger, right: event.clientX + finger, top: event.clientY - finger, bottom: event.clientY + finger }
    }, true)
    document.addEventListener('click', event => {
      if (owner && !fresh && !card.contains(event.target)) fold()
    })
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && owner) return fold()
      const { left, right, top, bottom } = place(document.activeElement)
      touch(document.activeElement, (left + right) / 2, (top + bottom) / 2)
    }, true)
    addEventListener('scroll', settle, { passive: true })
    addEventListener('resize', () => owner && hide())
    addEventListener('hashchange', () => owner && hide())
  }
}
