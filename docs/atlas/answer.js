globalThis.G ??= {}
{
  const G = globalThis.G
  const h = G.h
  const gap = 12, widest = 480
  let card, owner, low = false

  const roof = () => document.querySelector('.bar')?.getBoundingClientRect().bottom ?? 0
  const half = () => (roof() + innerHeight) / 2
  const place = target => target.getBoundingClientRect()
  const read = fig => {
    const { top, bottom } = place(fig.querySelector('.sign') ?? fig.querySelector('.say'))
    return top >= roof() - gap && bottom <= innerHeight + gap
  }
  const near = fig => {
    const { top, bottom } = place(fig.querySelector('.fig-draw'))
    return bottom > roof() + 5 * gap && top < innerHeight - 5 * gap
  }
  const wanted = fig => fig.isConnected && near(fig) && !read(fig)
  const hide = () => {
    owner = null
    card.hidden = true
  }
  const settle = () => owner && !wanted(owner) && hide()

  G.answer = (fig, topic) => {
    if (!card) return
    if (!wanted(fig)) return owner === fig && hide()
    owner = fig
    const [sign, say] = ['.fig-sign', '.say'].map(name => G.raw(fig.querySelector(name).innerHTML))
    G.paint(card, h`${topic && h`<strong>${topic}</strong>`}${sign}<p>${say}</p>`)
    for (const link of card.querySelectorAll('a, button')) link.tabIndex = -1
    const { left, width } = place(fig)
    Object.assign(card.style, { left: `${left}px`, width: `${Math.min(width, widest)}px`, top: low ? `${roof() + gap}px` : 'auto', bottom: low ? 'auto' : `${gap}px` })
    card.hidden = false
  }

  G.answers = () => {
    card = document.createElement('div')
    card.className = 'answer'
    card.hidden = true
    card.setAttribute('aria-hidden', 'true')
    document.body.append(card)
    card.addEventListener('click', hide)
    document.addEventListener('pointerdown', event => {
      if (card.contains(event.target)) return
      low = event.clientY > half()
      if (owner && !owner.contains(event.target)) hide()
    }, true)
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && owner) return hide()
      const { top, bottom } = place(document.activeElement)
      low = (top + bottom) / 2 > half()
    }, true)
    addEventListener('scroll', settle, { passive: true })
    addEventListener('resize', settle)
    addEventListener('hashchange', () => owner && hide())
  }
}
