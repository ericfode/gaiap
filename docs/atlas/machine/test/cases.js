globalThis.G ??= {}
{
  const G = globalThis.G
  const dice = (seed = 7) => () => seed = seed * 48271 % 2147483647
  const list = (count, make) => Array.from({ length: count }, (_, k) => make(k))

  const lines = count => {
    const roll = dice()
    return list(count, k => `${k} ${'·'.repeat(roll() % 40)} ${roll()}\n`).join('')
  }

  const entries = count => {
    const roll = dice()
    const entry = id => ({
      id,
      name: `entry ${roll() % 900}`,
      amount: roll() / 100,
      open: roll() % 2 === 0,
      paid: null,
      lines: list(roll() % 4, () => [roll() % 1000, roll() / 1e12]),
      note: 'a "quoted" word and a \\ stroke',
    })
    return JSON.stringify(list(count, entry), null, 1)
  }

  G.cases = [
    { says: 'Prints its arguments', args: ['hello', 'machine'] },
    { says: 'Repeats standard input', args: ['echo'], input: lines(200) },
    { says: 'Reads a file, misses another, writes a third', args: ['file', 'lines.txt', 'missing.txt'], files: { 'lines.txt': lines(5000) } },
    { says: 'Multiplies and divides 64 and 128-bit numbers', args: ['wide'] },
    { says: 'Parses a few hundred kilobytes of JSON', args: ['json'], input: entries(2000) },
    { says: 'Stops at broken JSON', args: ['json'], input: '{"a": [1, 2, tru]}' },
    { says: 'Works on sixteen bytes at once with SSE2', args: ['lanes'] },
    { says: 'Allocates 512 megabytes', args: ['room'] },
    { says: 'Leaves with a code of its own', args: ['code', '7'] },
    { says: 'Writes to address zero and dies', args: ['crash'] },
    { says: 'Survives a division by zero and a full stack', args: ['rescue'] },
  ]
}
