import * as bodies from './bodies.js'
import * as marks from './marks.js'
import * as passes from './passes.js'
import { build, built, halves, layout, letterSheet, release, target, traceSheet } from './gl.js'
import { range, sum } from './math.js'
import { makeShapes } from './shapes.js'

export const makePainter = async (canvas, atlas) => {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, preserveDrawingBuffer: true })
  for (const name of ['EXT_color_buffer_float', 'EXT_float_blend', 'OES_texture_float_linear']) gl.getExtension(name)
  const kinds = Object.fromEntries(Object.entries({ ...marks, ...bodies, ...passes }).map(([name, source]) => [name, { ...source, ...build(gl, source) }]))
  await built(gl, Object.values(kinds))
  const letters = letterSheet(gl, atlas), traces = traceSheet(gl)
  const empty = gl.createVertexArray()

  const piles = {}
  for (const [name, { fields }] of Object.entries(kinds)) if (fields) {
    const buffer = gl.createBuffer()
    piles[name] = { size: sum(fields), data: new Float32Array(sum(fields) * 256), count: 0, at: 0, buffer, array: layout(gl, fields, buffer) }
  }

  let width, height, total, stages = [], steps = []
  const fit = (wide, high) => {
    if (total) [total, ...stages, ...steps].forEach(old => release(gl, old))
    canvas.width = width = wide
    canvas.height = height = high
    stages = range(4).map(() => target(gl, wide, high, true))
    total = target(gl, wide, high)
    steps = halves(gl, wide, high, 7)
  }

  let camera, after, middle, mood, open = null
  const eye = [0, 0, 0]
  const near = at => at.map((x, i) => x - eye[i])

  const send = ({ place }) => {
    gl.uniformMatrix4fv(place('view'), false, camera.view)
    gl.uniform4f(place('lens'), camera.focal * height / 1080, width, height, camera.near)
  }
  const cast = ({ place }) => {
    const { lamp, sky, deep, walls = [] } = mood
    gl.uniform4f(place('lamp'), ...near(lamp.at), lamp.size)
    gl.uniform4f(place('lampTone'), ...lamp.tone, lamp.reach)
    gl.uniform3f(place('sky'), ...sky)
    gl.uniform3f(place('deep'), ...deep)
    gl.uniform1i(place('walls'), walls.length)
    if (!walls.length) return
    gl.uniform3fv(place('wallAt'), walls.flatMap(({ at }) => near(at)))
    gl.uniform3fv(place('wallHalf'), walls.flatMap(({ half }) => half))
  }
  const breathe = ({ place }) => gl.uniform4f(place('air'), ...mood.air.tone, mood.air.thick)
  const read = image => () => {
    gl.activeTexture(gl.TEXTURE0)
    gl.bindTexture(gl.TEXTURE_2D, image)
  }
  const extra = {
    spark(kind) {
      gl.uniformMatrix4fv(kind.place('after'), false, after.view)
      gl.uniformMatrix4fv(kind.place('middle'), false, middle.view)
      gl.uniform3f(kind.place('moved'), ...near(after.eye))
      gl.uniform3f(kind.place('halfMoved'), ...near(middle.eye))
      gl.uniform2f(kind.place('focus'), camera.focus, camera.iris)
      breathe(kind)
    },
    glyph: read(letters),
    ribbon: read(traces),
    solid: cast,
    grains: cast,
    shine(kind) {
      const { leaf, thin = [1, 1, 1], spills = [] } = mood
      cast(kind)
      gl.uniform3f(kind.place('thin'), ...thin)
      gl.uniform1i(kind.place('spills'), spills.length)
      if (spills.length) {
        gl.uniform3fv(kind.place('spillAt'), spills.flatMap(({ at }) => near(at)))
        gl.uniform3fv(kind.place('spillTone'), spills.flatMap(({ tone }) => tone))
      }
      gl.uniform1f(kind.place('leaves'), leaf ? 1 : 0)
      if (leaf) {
        gl.uniform3f(kind.place('leafAt'), ...near(leaf.at))
        gl.uniform3f(kind.place('leafRight'), ...leaf.right)
        gl.uniform3f(kind.place('leafUp'), ...leaf.up)
      }
    },
    pool: ({ place }) => gl.uniform3f(place('origin'), ...eye.map(x => x % 1000)),
  }

  const flush = () => {
    const pile = piles[open]
    if (!open || !pile.count) return
    const kind = kinds[open]
    gl.useProgram(kind.program)
    send(kind)
    extra[open]?.(kind)
    gl.bindVertexArray(pile.array)
    gl.bindBuffer(gl.ARRAY_BUFFER, pile.buffer)
    gl.bufferData(gl.ARRAY_BUFFER, pile.data.subarray(0, pile.count * pile.size), gl.STREAM_DRAW)
    gl.depthMask(Boolean(kind.solid))
    if (kind.multiply) gl.blendFunc(gl.ZERO, gl.SRC_COLOR)
    if (kind.box) gl.drawArraysInstanced(gl.TRIANGLES, 0, 36, pile.count)
    else gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, pile.count)
    if (kind.multiply) gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
    pile.count = 0
  }

  const claim = name => {
    if (open !== name) {
      flush()
      open = name
    }
    const pile = piles[name]
    if ((pile.count + 1) * pile.size > pile.data.length) {
      const more = new Float32Array(pile.data.length * 2)
      more.set(pile.data)
      pile.data = more
    }
    pile.at = pile.count++ * pile.size
    return pile
  }
  const put = (name, ...values) => {
    const { data, at } = claim(name)
    data.set(values, at)
  }

  const pass = (kind, into, from, gains = [1, 0, 0, 0]) => {
    const { program, place } = kinds[kind]
    gl.useProgram(program)
    gl.bindFramebuffer(gl.FRAMEBUFFER, into?.frame ?? null)
    gl.viewport(0, 0, into?.width ?? width, into?.height ?? height)
    gl.bindVertexArray(empty)
    from.forEach(({ image }, i) => {
      gl.activeTexture(gl.TEXTURE0 + i)
      gl.bindTexture(gl.TEXTURE_2D, image)
    })
    gl.uniform1iv(place('images'), from.map((_, i) => i))
    gl.uniform4f(place('gains'), ...gains)
    gl.drawArrays(gl.TRIANGLES, 0, 3)
  }

  const only = (depth, blend) => {
    depth ? gl.enable(gl.DEPTH_TEST) : gl.disable(gl.DEPTH_TEST)
    blend ? gl.enable(gl.BLEND) : gl.disable(gl.BLEND)
  }

  let turn = 0
  const gains = range(4).map(() => 0)
  const settle = () => {
    if (!gains.some(Boolean)) return
    only(false, true)
    gl.blendFunc(gl.ONE, gl.ONE)
    pass('add', total, stages, gains)
    gains.fill(0)
  }
  const collect = gain => {
    flush()
    gains[turn] = gain
    if (turn === stages.length - 1) settle()
  }

  const wash = (tone, keepDepth) => {
    gl.bindFramebuffer(gl.FRAMEBUFFER, stages[turn].frame)
    gl.viewport(0, 0, width, height)
    gl.depthMask(true)
    gl.clearColor(...tone, 1)
    gl.clear(keepDepth ? gl.COLOR_BUFFER_BIT : gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
    only(true, true)
    gl.depthFunc(gl.LEQUAL)
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
  }

  return {
    fit,
    start() {
      turn = -1
      gl.bindFramebuffer(gl.FRAMEBUFFER, total.frame)
      gl.clearColor(0, 0, 0, 1)
      gl.clear(gl.COLOR_BUFFER_BIT)
    },
    view(from, light, tone, streak) {
      camera = from
      after = streak?.to ?? from
      middle = streak?.middle ?? from
      mood = light
      eye.splice(0, 3, ...from.eye)
      open = null
      if (streak) settle()
      else turn = (turn + 1) % stages.length
      wash(tone, Boolean(streak))
    },
    collect,
    through(work) {
      flush()
      gl.disable(gl.DEPTH_TEST)
      work()
      flush()
      gl.enable(gl.DEPTH_TEST)
    },
    under(work) {
      flush()
      gl.depthMask(true)
      gl.clear(gl.DEPTH_BUFFER_BIT)
      gl.colorMask(false, false, false, false)
      work()
      flush()
      gl.colorMask(true, true, true, true)
      work()
      flush()
    },
    trace(values, across, down) {
      flush()
      gl.activeTexture(gl.TEXTURE0)
      gl.bindTexture(gl.TEXTURE_2D, traces)
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, across, down, 0, gl.RED, gl.FLOAT, values)
    },
    ...makeShapes(put, eye, claim),
    finish(haze, seed) {
      settle()
      only(false, false)
      steps.forEach((step, i) => pass('down', step, [i ? steps[i - 1] : total]))
      gl.enable(gl.BLEND)
      gl.blendFunc(gl.ONE, gl.ONE)
      for (let i = steps.length - 1; i > 0; i--) pass('up', steps[i - 1], [steps[i]], [0.9, 0, 0, 0])
      gl.disable(gl.BLEND)
      pass('print', null, [total, steps[0]], [haze, seed, 0.006, 0])
    },
    pixels(into) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null)
      gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, into)
      return into
    },
  }
}
