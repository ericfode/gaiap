{
  const { cases, recorded, machine } = globalThis.G
  const alike = (bytes, text) => {
    const wanted = new TextEncoder().encode(text)
    return bytes.length === wanted.length && bytes.every((byte, k) => byte === wanted[k])
  }

  const show = ({ says, args, differs, ms }) => {
    const row = document.createElement('tr')
    for (const text of [args.join(' '), says, differs.length ? `differs in ${differs.join(' and ')}` : 'same', ms.toFixed(1)]) row.append(Object.assign(document.createElement('td'), { textContent: text }))
    document.querySelector('tbody').append(row)
  }

  const trial = async ({ says, args, input, files }, k) => {
    const program = await machine.unpack(recorded.programs[args[0]])
    const { code, output, errors, ms } = await machine.run({ program, args, input, files, env: {}, bytes: true })
    const wanted = recorded.answers[k]
    const checks = { code: code === wanted.code, output: alike(output, wanted.output), errors: alike(errors, wanted.errors) }
    return { says, args, ms, differs: Object.keys(checks).filter(name => !checks[name]) }
  }

  const all = async () => {
    const done = []
    for (const [k, one] of cases.entries()) {
      done.push(await trial(one, k))
      show(done.at(-1))
    }
    return done
  }

  globalThis.G.trials = all()
}
