import { length } from './clock.js'
import { drawStation, lightStation } from './station.js'
import { drawPlatform, lightPlatform } from './platform.js'
import { drawNetwork, lightCrowd, lightThrough } from './network.js'
import { drawBalance } from './balance.js'
import { drawSiding, lightSiding } from './siding.js'
import { drawRoute, lightRoute } from './route.js'
import { drawLiving, drawPage, lightLiving } from './page.js'
import { drawJobs } from './jobs.js'
import { drawEdge } from './edge.js'
import { drawShips, lightShips } from './ships.js'
import { drawWater } from './water.js'
import { drawLabels } from './labels.js'
import { drawPair } from './pair.js'
import { drawWheel, lightWheel } from './wheel.js'
import { drawBeats } from './beats.js'
import { drawNext, lightNext } from './next.js'
import { drawEnding, lightEnding } from './ending.js'

export const scenes = [
  { from: 0, to: 40, draw: drawStation, lights: lightStation },
  { from: 17, to: 40, draw: drawPlatform, lights: (a, b, brush) => lightPlatform(a, brush) },
  { from: 75, to: 122.9, draw: drawPage },
  { from: 81, to: 83, lights: lightThrough },
  { from: 82, to: 122.2, draw: drawLiving, lights: lightLiving },
  { from: 87.8, to: 112, draw: drawJobs },
  { from: 86.4, to: 108.4, draw: drawEdge },
  { from: 96, to: 99.4, draw: drawWater },
  { from: 87.8, to: 112, draw: drawShips, lights: lightShips },
  { from: 87.8, to: 112, draw: drawLabels },
  { from: 107.4, to: 112, draw: drawPair },
  { from: 111, to: 117.3, draw: drawWheel, lights: lightWheel },
  { from: 116, to: 122.2, draw: drawBeats },
  { from: 120.2, to: 122.6, draw: drawNext, lights: lightNext },
  { from: 121.6, to: length, draw: drawEnding, lights: lightEnding },
  { from: 34.5, to: 84, draw: drawNetwork, lights: lightCrowd },
  { from: 62, to: 75.6, draw: drawBalance },
  { from: 53.5, to: 63.4, draw: drawSiding, lights: lightSiding },
  { from: 75.6, to: 82.2, draw: drawRoute, lights: lightRoute },
]
