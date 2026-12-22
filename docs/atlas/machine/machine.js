globalThis.G ??= {}
{
  const G = globalThis.G
  const here = globalThis.document?.currentScript?.src

  const engine = () => {
    const ENDED = 3
    const escaped = {}
    const problems = {
      1: 'This file is not a Linux program',
      2: 'This program is not built for x86-64 Linux',
      3: 'This program needs a dynamic loader. Link it statically',
      4: 'This program file is damaged',
    }

    const bytesOf = given => {
      if (typeof given === 'string') return new TextEncoder().encode(given)
      return ArrayBuffer.isView(given) ? new Uint8Array(given.buffer, given.byteOffset, given.byteLength) : new Uint8Array(given ?? 0)
    }

    const join = parts => {
      const whole = new Uint8Array(parts.reduce((sum, part) => sum + part.length, 0))
      let at = 0
      for (const part of parts) {
        whole.set(part, at)
        at += part.length
      }
      return whole
    }

    const open = async core => {
      const said = { 1: [], 2: [] }
      const view = (at, size) => new Uint8Array(m.memory.buffer, at >>> 0, size)
      const host = {
        escape: () => { throw escaped },
        emit: (stream, at, size) => { said[stream].push(view(at, size).slice()) },
        clock: kind => kind ? performance.now() : Date.now(),
        scatter: (at, size) => { crypto.getRandomValues(view(at, size)) },
      }
      const { exports: m } = await WebAssembly.instantiate(core, { host })
      const stack = m.__stack_pointer, top = stack.value
      const guard = (work, otherwise) => {
        try {
          return work()
        } catch (thrown) {
          if (thrown !== escaped) throw thrown
          stack.value = top
          return otherwise()
        }
      }
      const put = given => {
        const bytes = bytesOf(given)
        const at = m.reserve(bytes.length + 1)
        view(at, bytes.length).set(bytes)
        return [at, bytes.length]
      }
      const settle = () => guard(() => m.settle(), settle)
      return { m, said, put, step: count => guard(() => m.run(count), settle) }
    }

    const fill = ({ m, put }, { program, args = [], input = '', files = {}, env = { PATH: '/bin' } }) => {
      m.prepare()
      for (const word of args) m.add_word(...put(String(word)))
      for (const [name, value] of Object.entries(env)) m.add_setting(...put(`${name}=${value}`))
      for (const [name, content] of Object.entries(files)) m.add_file(...put(name), ...put(content))
      m.add_input(...put(input))
      const problem = m.boot(...put(program))
      if (problem) throw new Error(problems[problem])
    }

    const report = ({ m, said }, bytes, ms) => {
      const words = new TextDecoder('utf-8', { ignoreBOM: true })
      const [output, errors] = [said[1], said[2]].map(join).map(all => bytes ? all : words.decode(all))
      const stopped = m.signal() ? { signal: m.signal(), place: `0x${m.place().toString(16)}` } : {}
      return { code: m.result(), output, errors, ms, ...stopped }
    }

    const run = async (core, { bytes, limit = 60000, ...job }, rest) => {
      const machine = await open(core)
      const start = performance.now()
      fill(machine, job)
      for (let count = 1024; machine.step(count) !== ENDED; count = Math.min(count * 2, 1 << 18)) {
        if (performance.now() - start > limit) throw new Error(`The program ran for more than ${limit} ms`)
        if (rest) await rest()
      }
      return report(machine, bytes, performance.now() - start)
    }

    return { run }
  }

  const serve = make => {
    const { run } = make()
    let core
    globalThis.onmessage = async ({ data: { id, bytes, job } }) => {
      try {
        core ??= await WebAssembly.compile(bytes)
        postMessage({ id, result: job && await run(core, job) })
      } catch (error) {
        postMessage({ id, problem: error.message })
      }
    }
  }

  const unpack = async text => {
    const packed = Uint8Array.from(atob(text), letter => letter.charCodeAt(0))
    const plain = new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))
    return new Uint8Array(await new Response(plain).arrayBuffer())
  }

  const fetched = async () => {
    const reply = await fetch(new URL('core.wasm', here))
    if (!reply.ok) throw new Error(`core.wasm: ${reply.status}`)
    return new Uint8Array(await reply.arrayBuffer())
  }

  const injected = () => new Promise((resolve, reject) => {
    const fail = () => reject(new Error('The core of the machine did not load'))
    if (!here) return fail()
    const script = document.createElement('script')
    script.src = new URL('core.js', here)
    script.onload = () => resolve(unpack(G.machineCore))
    script.onerror = fail
    document.head.append(script)
  })

  const isolated = globalThis.origin === 'null'
  const find = () => G.machineCore ? unpack(G.machineCore) : isolated ? injected() : fetched().catch(injected)

  const once = make => {
    let made
    return () => made ??= make().catch(error => {
      made = undefined
      throw error
    })
  }
  const load = once(find)

  const desk = worker => {
    const waiting = new Map()
    let count = 0
    worker.onmessage = ({ data: { id, result, problem } }) => {
      const { resolve, reject } = waiting.get(id)
      waiting.delete(id)
      if (problem) reject(new Error(problem))
      else resolve(result)
    }
    return message => new Promise((resolve, reject) => {
      waiting.set(++count, { resolve, reject })
      worker.postMessage({ id: count, ...message })
    })
  }

  const PATIENCE = 5000
  const trouble = worker => new Promise((_, reject) => {
    const fail = event => {
      event?.preventDefault()
      reject(new Error('The worker did not start'))
    }
    worker.onerror = fail
    setTimeout(fail, PATIENCE)
  })

  const hire = async () => {
    const bytes = await load()
    const url = URL.createObjectURL(new Blob([`(${serve})(${engine})`], { type: 'text/javascript' }))
    const worker = new Worker(url)
    const ask = desk(worker)
    try {
      await Promise.race([ask({ bytes }), trouble(worker)])
    } catch (error) {
      worker.terminate()
      throw error
    }
    URL.revokeObjectURL(url)
    return job => ask({ job })
  }

  const pause = () => new Promise(resolve => {
    const { port1, port2 } = new MessageChannel()
    port1.onmessage = () => {
      port1.close()
      resolve()
    }
    port2.postMessage(0)
  })

  const FRAME = 12
  const stay = async () => {
    const core = await WebAssembly.compile(await load())
    const { run } = engine()
    return job => {
      let since = performance.now()
      return run(core, job, async () => {
        if (performance.now() - since < FRAME) return
        await pause()
        since = performance.now()
      })
    }
  }

  const start = once(() => hire().catch(stay))

  G.machine = {
    ready: async () => { await start() },
    run: async job => (await start())(job),
    unpack,
  }
}
