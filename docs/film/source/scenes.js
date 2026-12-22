import { length } from './clock.js'
import { drawStation, lightStation } from './station.js'
import { drawPlatform, lightPlatform } from './platform.js'
import { drawNetwork, lightCrowd, lightThrough } from './network.js'
import { drawBalance } from './balance.js'
import { drawSiding, lightSiding } from './siding.js'
import { drawRoute, lightRoute } from './route.js'
import { drawLiving, drawPage, lightLiving } from './page.js'
import { drawCity, drawFacts } from './city.js'
import { drawTunnels, lightTunnels } from './tunnels.js'
import { drawTwins, lightTwins } from './twins.js'
import { drawBeats } from './beats.js'
import { drawEnding, lightEnding } from './ending.js'

export const scenes = [
  { from: 0, to: 40, draw: drawStation, lights: lightStation },
  { from: 17, to: 40, draw: drawPlatform, lights: (a, b, brush) => lightPlatform(a, brush) },
  { from: 75, to: 122.9, draw: drawPage },
  { from: 81, to: 83, lights: lightThrough },
  { from: 88.6, to: 110, draw: drawCity },
  { from: 82, to: 122.2, draw: drawLiving, lights: lightLiving },
  { from: 88.6, to: 110, draw: drawFacts },
  { from: 95.5, to: 100.5, draw: drawTunnels, lights: lightTunnels },
  { from: 97.3, to: 108.7, draw: drawTwins, lights: lightTwins },
  { from: 116, to: 122.2, draw: drawBeats },
  { from: 121.6, to: length, draw: drawEnding, lights: lightEnding },
  { from: 34.5, to: 84, draw: drawNetwork, lights: lightCrowd },
  { from: 62, to: 75.6, draw: drawBalance },
  { from: 53.5, to: 63.4, draw: drawSiding, lights: lightSiding },
  { from: 75.6, to: 82.2, draw: drawRoute, lights: lightRoute },
]
