globalThis.G ??= {}
{
  const G = globalThis.G
  let bubble, owner

  const place = (x, y) => {
    const { width, height } = bubble.getBoundingClientRect()
    const above = y - height - 14
    bubble.style.left = `${G.clamp(x - width / 2, 8, innerWidth - width - 8)}px`
    bubble.style.top = `${above > 8 ? above : y + 22}px`
  }
  const show = (target, x, y) => {
    if (owner !== target || bubble.textContent !== target.dataset.tip) {
      owner = target
      bubble.textContent = target.dataset.tip
      bubble.hidden = false
    }
    place(x, y)
  }
  const hide = () => {
    owner = null
    bubble.hidden = true
  }
  const find = event => event.target.closest?.('[data-tip]')
  const middle = target => {
    const box = target.getBoundingClientRect()
    return [box.left + box.width / 2, box.top]
  }

  G.tips = () => {
    bubble = document.createElement('div')
    bubble.className = 'tip'
    bubble.hidden = true
    bubble.setAttribute('aria-hidden', 'true')
    document.body.append(bubble)
    document.addEventListener('pointermove', event => {
      const target = find(event)
      if (target) show(target, event.clientX, event.clientY)
      else if (owner && owner !== document.activeElement) hide()
    })
    document.addEventListener('pointerdown', event => {
      const target = find(event)
      if (target) show(target, event.clientX, event.clientY)
      else if (owner) hide()
    })
    document.addEventListener('focusin', event => {
      const target = find(event)
      if (target?.matches(':focus-visible')) show(target, ...middle(target))
      else if (owner && !target) hide()
    })
    document.addEventListener('keydown', event => event.key === 'Escape' && owner && hide())
    addEventListener('scroll', () => owner && hide(), { passive: true })
  }
}
