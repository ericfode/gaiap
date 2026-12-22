import { ceil, max, sum } from './math.js'

const compile = (gl, kind, source) => {
  const shader = gl.createShader(kind)
  gl.shaderSource(shader, source)
  gl.compileShader(shader)
  return shader
}

const numbered = source => source.split('\n').map((line, i) => `${i + 1} ${line}`).join('\n')

export const build = (gl, { vertex, fragment }) => {
  const program = gl.createProgram(), places = {}
  const parts = [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]].map(([kind, source]) => ({ source, shader: compile(gl, kind, source) }))
  parts.forEach(({ shader }) => gl.attachShader(program, shader))
  gl.linkProgram(program)
  const check = () => {
    if (gl.getProgramParameter(program, gl.LINK_STATUS)) return
    const wrong = parts.filter(({ shader }) => !gl.getShaderParameter(shader, gl.COMPILE_STATUS))
    throw new Error([gl.getProgramInfoLog(program), ...wrong.flatMap(({ shader, source }) => [gl.getShaderInfoLog(shader), numbered(source)])].join('\n'))
  }
  return { program, check, place: name => places[name] ??= gl.getUniformLocation(program, name) }
}

export const built = async (gl, programs) => {
  const watch = gl.getExtension('KHR_parallel_shader_compile')
  const waiting = ({ program }) => !gl.getProgramParameter(program, watch.COMPLETION_STATUS_KHR)
  while (watch && programs.some(waiting)) await new Promise(done => setTimeout(done, 16))
  programs.forEach(({ check }) => check())
}

export const layout = (gl, fields, buffer) => {
  const array = gl.createVertexArray(), stride = sum(fields) * 4
  gl.bindVertexArray(array)
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer)
  fields.reduce((offset, size, i) => {
    gl.enableVertexAttribArray(i)
    gl.vertexAttribPointer(i, size, gl.FLOAT, false, stride, offset)
    gl.vertexAttribDivisor(i, 1)
    return offset + size * 4
  }, 0)
  return array
}

const texture = (gl, settings) => {
  const image = gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D, image)
  for (const [name, value] of Object.entries(settings)) gl.texParameteri(gl.TEXTURE_2D, gl[name], gl[value])
  return image
}

const smooth = { TEXTURE_MIN_FILTER: 'LINEAR', TEXTURE_MAG_FILTER: 'LINEAR', TEXTURE_WRAP_S: 'CLAMP_TO_EDGE', TEXTURE_WRAP_T: 'CLAMP_TO_EDGE' }

export const target = (gl, width, height, deep) => {
  const image = texture(gl, smooth), frame = gl.createFramebuffer()
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA16F, width, height)
  gl.bindFramebuffer(gl.FRAMEBUFFER, frame)
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, image, 0)
  const depth = deep ? gl.createRenderbuffer() : null
  if (deep) {
    gl.bindRenderbuffer(gl.RENDERBUFFER, depth)
    gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT32F, width, height)
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, depth)
  }
  return { image, frame, depth, width, height }
}

export const release = (gl, { image, frame, depth }) => {
  gl.deleteFramebuffer(frame)
  gl.deleteTexture(image)
  gl.deleteRenderbuffer(depth)
}

const half = size => max(1, ceil(size / 2))

export const halves = (gl, width, height, count) => {
  const steps = []
  for (let w = half(width), h = half(height); steps.length < count; w = half(w), h = half(h)) steps.push(target(gl, w, h))
  return steps
}

export const letterSheet = (gl, atlas) => {
  const image = texture(gl, { TEXTURE_MIN_FILTER: 'LINEAR_MIPMAP_LINEAR' }), sharp = gl.getExtension('EXT_texture_filter_anisotropic')
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1)
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, atlas)
  gl.generateMipmap(gl.TEXTURE_2D)
  if (sharp) gl.texParameterf(gl.TEXTURE_2D, sharp.TEXTURE_MAX_ANISOTROPY_EXT, 8)
  return image
}

export const traceSheet = gl => {
  const image = texture(gl, smooth)
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, 1, 1, 0, gl.RED, gl.FLOAT, new Float32Array([1]))
  return image
}
