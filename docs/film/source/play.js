import { length } from './clock.js'
import { openFilm } from './film.js'

const play = async () => {
  const film = await openFilm(document.querySelector('canvas'))
  const began = performance.now()
  const step = () => {
    film.draw(location.hash ? Number(location.hash.slice(1)) : (performance.now() - began) / 1000 % length)
    requestAnimationFrame(step)
  }
  step()
}

if (!navigator.webdriver) play()
