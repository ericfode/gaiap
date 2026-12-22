import { length } from './clock.js'
import { drawStation, lightStation } from './station.js'
import { drawPlatform, lightPlatform } from './platform.js'
import { drawNetwork, lightCrowd, lightThrough } from './network.js'
import { drawBalance } from './balance.js'
import { drawLegend } from './legend.js'
import { drawSiding, lightSiding } from './siding.js'
import { drawRoute, lightRoute } from './route.js'
import { drawLiving, drawPage, lightLiving } from './page.js'
import { drawJobs } from './jobs.js'
import { drawEdge } from './edge.js'
import { drawHelps, lightHelps } from './helps.js'
import { drawRoom } from './room.js'
import { drawTotal } from './total.js'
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
  { from: 87.8, to: 108.5, draw: drawJobs },
  { from: 86.4, to: 112.7, draw: drawEdge },
  { from: 96.4, to: 104.4, draw: drawWater },
  { from: 101.3, to: 104.4, draw: drawHelps, lights: lightHelps },
  { from: 104.8, to: 108.5, draw: drawRoom },
  { from: 87.8, to: 108.5, draw: drawShips, lights: lightShips },
  { from: 87.8, to: 108.5, draw: drawLabels },
  { from: 89.1, to: 108.2, lights: (a, b, brush, camera) => drawTotal(a, brush, camera) },
  { from: 108, to: 112.5, draw: drawPair },
  { from: 112, to: 117.4, draw: drawWheel, lights: lightWheel },
  { from: 116, to: 122.2, draw: drawBeats },
  { from: 120.2, to: 122.6, draw: drawNext, lights: lightNext },
  { from: 121.6, to: length, draw: drawEnding, lights: lightEnding },
  { from: 34.5, to: 84, draw: drawNetwork, lights: lightCrowd },
  { from: 49.8, to: 52.7, draw: drawLegend },
  { from: 62, to: 75.6, draw: drawBalance },
  { from: 53.5, to: 63.4, draw: drawSiding, lights: lightSiding },
  { from: 75.6, to: 82.2, draw: drawRoute, lights: lightRoute },
]
