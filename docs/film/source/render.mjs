import { createServer } from 'node:http'
import { createRequire } from 'node:module'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import { existsSync } from 'node:fs'
import { readFile, rename, rm, writeFile } from 'node:fs/promises'
import { extname, join, dirname, normalize } from 'node:path'
import { fileURLToPath } from 'node:url'

const { chromium } = createRequire(import.meta.url)('playwright')
const here = dirname(fileURLToPath(import.meta.url))
const docs = join(here, '..', '..')
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2' }
const { length } = JSON.parse(await readFile(join(here, 'timeline.json')))

const [mode, ...rest] = process.argv.slice(2)
const plain = rest.filter(word => !word.startsWith('--'))
const options = Object.fromEntries(rest.filter(word => word.startsWith('--')).map(word => word.slice(2).split('=')))
const [width, height] = (options.size ?? '1920x1080').split('x').map(Number)
const samples = Number(options.samples ?? 8)
const rate = Number(options.rate ?? 60)

const body = async request => {
  const parts = []
  for await (const part of request) parts.push(part)
  return Buffer.concat(parts)
}

const serve = async take => {
  const server = createServer(async (request, response) => {
    if (request.method === 'POST') {
      await take(await body(request))
      return response.end()
    }
    const path = normalize(decodeURIComponent(new URL(request.url, 'http://film').pathname))
    const file = await readFile(join(docs, path)).catch(() => null)
    response.writeHead(file ? 200 : 404, { 'content-type': kinds[extname(path)] ?? 'application/octet-stream' })
    response.end(file)
  })
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  return server
}

const ended = async child => {
  const [code] = await once(child, 'close')
  if (code) throw new Error(`ffmpeg ended with ${code}`)
}

const withFilm = async (size, take, work) => {
  const server = await serve(take)
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage()
    page.on('pageerror', error => console.error(error.message))
    page.on('console', line => line.type() === 'error' && console.error(line.text()))
    await page.goto(`http://127.0.0.1:${server.address().port}/film/source/index.html`)
    await page.evaluate(async size => {
      const { openFilm } = await import('./film.js')
      globalThis.film = await openFilm(document.querySelector('canvas'), size)
    }, size)
    return await work(page)
  } finally {
    await browser.close()
    server.close()
    server.closeAllConnections()
  }
}

const beat = 100
const encoder = file => {
  const taken = ['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${width}x${height}`, '-r', `${rate}`, '-i', '-']
  const quality = ['-c:v', 'libx264', '-preset', options.preset ?? 'medium', '-tune', 'grain', '-crf', options.crf ?? '14', '-pix_fmt', 'yuv420p', '-maxrate', '100M', '-bufsize', '100M', '-x264-params', 'chroma-qp-offset=-6']
  const dither = 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+area'
  const color = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-color_range', 'tv']
  const look = ['-vf', `vflip,format=gbrp16le,${dither},format=yuv420p`, ...quality, ...color, '-video_track_timescale', `${rate * beat}`]
  const child = spawn('ffmpeg', ['-y', '-loglevel', 'error', ...taken, ...look, file], { stdio: ['pipe', 'inherit', 'inherit'] })
  return {
    write: bytes => child.stdin.write(bytes) || once(child.stdin, 'drain'),
    end: () => {
      child.stdin.end()
      return ended(child)
    },
  }
}

const clip = async (first, last, file, tell) => {
  const out = encoder(file)
  await withFilm({ width, height }, bytes => out.write(bytes), async page => {
    const began = Date.now()
    for (let n = first; n < last; n += 30) {
      await page.evaluate(async ({ from, to, rate, samples }) => {
        const bytes = new Uint8Array(film.size.width * film.size.height * 4)
        let sent
        for (let k = from; k < to; k++) {
          film.draw(k / rate, { samples, open: 1 / rate })
          film.pixels(bytes)
          await sent
          sent = fetch('/frame', { method: 'POST', body: bytes })
        }
        await sent
      }, { from: n, to: Math.min(n + 30, last), rate, samples })
      tell?.(Math.min(n + 30, last) - first, (Date.now() - began) / 1000)
    }
  })
  await out.end()
}

const still = (times, file) => withFilm({ width, height }, null, async page => {
  for (const t of times) {
    const url = await page.evaluate(({ t, samples }) => {
      film.draw(t, { samples })
      return document.querySelector('canvas').toDataURL('image/png')
    }, { t, samples })
    await writeFile(times.length > 1 ? file.replace('.png', `-${t.toFixed(2)}.png`) : file, Buffer.from(url.split(',')[1], 'base64'))
  }
})

const sheet = (times, file, columns) => withFilm({ width, height }, null, async page => {
  const url = await page.evaluate(({ times, samples, columns }) => {
    const canvas = document.querySelector('canvas'), page = document.createElement('canvas'), ctx = page.getContext('2d')
    page.width = columns * (film.size.width + 4)
    page.height = Math.ceil(times.length / columns) * (film.size.height + 4)
    ctx.fillStyle = '#444'
    ctx.fillRect(0, 0, page.width, page.height)
    ctx.font = '600 15px Overpass'
    times.forEach((t, i) => {
      film.draw(t, { samples })
      const x = i % columns * (film.size.width + 4), y = Math.floor(i / columns) * (film.size.height + 4)
      ctx.drawImage(canvas, x, y)
      ctx.fillStyle = '#ff0'
      ctx.fillText(t.toFixed(2), x + 5, y + 16)
    })
    return page.toDataURL('image/png')
  }, { times, samples, columns })
  await writeFile(file, Buffer.from(url.split(',')[1], 'base64'))
})

const joinParts = async (parts, frames, file) => {
  const list = `${file}.txt`, last = Math.round((length * rate - frames + 1) * beat)
  await writeFile(list, parts.map(part => `file '${part}'\n`).join(''))
  const timing = `setts=pts=PTS:dts=DTS:duration=if(eq(N\\,${frames - 1})\\,${last}\\,${beat})`
  const look = ['-c', 'copy', '-bsf:v', timing, '-video_track_timescale', `${rate * beat}`, '-movflags', '+faststart']
  await ended(spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, ...look, file], { stdio: 'inherit' }))
  await Promise.all([...parts, list].map(part => rm(part)))
}

const whole = async file => {
  const frames = Math.ceil(length * rate), long = Math.ceil(frames / Number(options.parts ?? 27)), began = Date.now()
  const parts = Array.from({ length: Math.ceil(frames / long) }, (_, i) => `${file}.${i}.mp4`)
  const waiting = parts.entries()
  let done = 0
  const work = async () => {
    for (const [i, part] of waiting) {
      const first = i * long, last = Math.min(first + long, frames)
      if (!('resume' in options && existsSync(part))) {
        await clip(first, last, `${part}.new.mp4`)
        await rename(`${part}.new.mp4`, part)
      }
      done += last - first
      console.log(`${done} of ${frames} frames after ${((Date.now() - began) / 60000).toFixed(1)} minutes`)
    }
  }
  await Promise.all(Array.from({ length: Number(options.workers ?? 3) }, work))
  await joinParts(parts, frames, file)
}

const steps = (from, to, each) => Array.from({ length: Math.round((to - from) * each) }, (_, i) => from + i / each)

const modes = {
  still: (times, file) => still(times.split(',').map(Number), file),
  sheet: (from, to, each, file) => sheet(steps(Number(from), Number(to), Number(each)), file, Number(options.columns ?? 6)),
  clip: (from, to, file) => clip(Math.round(from * rate), Math.round(to * rate), file, (n, seconds) => console.log(`${n} frames, ${(seconds / n).toFixed(3)} s each`)),
  film: whole,
}

if (!modes[mode]) throw new Error('use still, sheet, clip or film')
await modes[mode](...plain)
