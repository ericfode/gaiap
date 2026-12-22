globalThis.G ??= {}
{
  const { G } = globalThis
  const { sum, range } = G

  const jobs = [
    {
      id: 'exchange', name: 'Exchange', ships: 64, trips: 320, seed: 11,
      route: [['Quarry', ['Ore', 'goods', -7680000]], ['Foundry', ['Works', 'fees', -1280000]], ['Aurora', ['Plate', 'sales', 21484275, 0.3], ['Fee', 'fees', -215075], ['Repairs', 'repairs', -352000]], ['Quarry']],
      fuel: [-512000, -960000, -832000],
      lost: [{ leg: 2, at: 0.45, value: 1245000 }],
    },
    {
      id: 'guests', name: 'Guests', ships: 38, trips: 190, seed: 5,
      route: [['Borealis', ['Food', 'goods', -3040000]], ['Quarry', ['Water', 'given', 0]], ['Aurora', ['Rooms', 'sales', 6129640, 0.28], ['Bar', 'sales', 3680000, 0.4], ['Power', 'fees', -1747940]]],
      fuel: [-760000, -600000],
      lost: [],
    },
    {
      id: 'salvage', name: 'Salvage', ships: 22, trips: 44, seed: 9,
      route: [['Aurora'], ['Wrecks', ['Cutting', 'fees', -440000, 0.4]], ['Foundry', ['Scrap', 'sales', 3111865, 1.35], ['Yard', 'fees', -120065], ['Repairs', 'repairs', -360000]]],
      fuel: [-528000, -616000],
      lost: [],
    },
    {
      id: 'freight', name: 'Freight', ships: 52, trips: 208, seed: 21,
      route: [['Kestrel', ['Docking', 'fees', -208000]], ['Borealis', ['Fares', 'sales', 6121130, 0.24], ['Docking', 'fees', -208000], ['Late', 'fees', -246530, 0.5, 14]], ['Kestrel', ['Repairs', 'repairs', -624000]]],
      fuel: [-1456000, -1248000],
      lost: [],
    },
    { id: 'idle', name: 'No job', ships: 26, trips: 0, route: [], fuel: [], lost: [] },
    {
      id: 'ice', name: 'Deep ice', ships: 30, trips: 114, seed: 31,
      route: [['Quarry'], ['Ice field', ['Drills', 'repairs', -912000]], ['Quarry', ['Refining', 'fees', -570000], ['Docking', 'fees', -321925], ['Ice', 'sales', 2940625, 0.3], ['Water', 'given', 0]]],
      fuel: [-1026000, -1482000],
      lost: [],
    },
    {
      id: 'vega', name: 'Vega', ships: 6, trips: 30, seed: 3,
      route: [['Aurora'], ['Vega', ['Ore', 'sales', 600000, 0.3]], ['Aurora']],
      fuel: [-420000, -480000],
      lost: [],
    },
    {
      id: 'guard', name: 'Guard', ships: 28, trips: 84, seed: 17,
      route: [['Aurora'], ['Borealis'], ['Aurora']],
      fuel: [0, 0],
      lost: [{ leg: 0, at: 0.7, value: 2490000 }],
    },
    {
      id: 'outer', name: 'Outer run', ships: 46, trips: 138, seed: 41,
      route: [['Aurora', ['Goods', 'goods', -2484000]], ['Borealis', ['Sales', 'sales', 4002000, 0.24], ['Repairs', 'repairs', -138000]], ['Far Reach', ['Tolls', 'fees', -690000], ['Sales', 'sales', 1285010, 0.5], ['Repairs', 'repairs', -828000]], ['Aurora']],
      fuel: [-552000, -1932000, -1197210],
      lost: [{ leg: 1, at: 0.62, value: 2490000 }, { leg: 1, at: 0.8, value: 2490000 }],
      short: { stops: 2, home: -552000 },
    },
  ]

  const kinds = { goods: 0.1, fees: 0.12, repairs: 0.75, fuel: 0.13, sales: 0.3, given: 0 }

  const dice = seed => () => {
    seed = seed + 0x6D2B79F5 | 0
    let t = Math.imul(seed ^ seed >>> 15, 1 | seed)
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t
    return ((t ^ t >>> 14) >>> 0) / 4294967296
  }
  const bell = roll => {
    const x = Math.sqrt(-2 * Math.log(1 - roll())) * Math.cos(2 * Math.PI * roll())
    return Math.abs(x) > 2.4 ? bell(roll) : x
  }

  const share = (total, weights) => {
    const all = sum(weights) || 1
    const exact = weights.map(w => total * w / all), whole = exact.map(Math.trunc)
    const left = total - sum(whole)
    const first = range(weights.length).toSorted((a, b) => Math.abs(exact[b] - whole[b]) - Math.abs(exact[a] - whole[a]) || a - b)
    for (const i of first.slice(0, Math.abs(left))) whole[i] += Math.sign(left)
    return whole
  }

  const steps = job => job.route.flatMap(([place, ...lines], stop) => [
    ...lines.map(([name, kind, total, spread = kinds[kind], hits]) => ({ stop, place, name, kind, total, spread, hits })),
    ...(stop < job.fuel.length ? [{ leg: stop, name: 'Fuel', kind: 'fuel', total: job.fuel[stop], spread: kinds.fuel }] : []),
  ])

  const week = job => {
    const roll = dice(job.seed ?? 1), list = steps(job)
    const gone = new Map(job.lost.map((loss, i) => [Math.floor((i + 0.6) * job.trips / job.lost.length * 0.8), loss]))
    const after = (step, loss) => (step.leg ?? step.stop) >= loss.leg + (step.leg == null ? 1 : 0)
    const amounts = list.map(step => {
      const hit = step.hits && new Set(range(job.trips).toSorted((a, b) => dice(job.seed + a)() - dice(job.seed + b)()).slice(0, step.hits))
      const weights = range(job.trips).map(i => {
        const w = Math.exp(bell(roll) * step.spread)
        return hit && !hit.has(i) || gone.has(i) && after(step, gone.get(i)) ? 0 : w
      })
      return share(step.total, weights)
    })
    return range(job.trips).map(i => {
      const parts = amounts.map(list => list[i])
      return { i, parts, end: sum(parts), lost: gone.get(i) ?? null }
    })
  }

  const total = (job, wanted) => sum(steps(job).filter(step => wanted(step.total)), step => step.total)
  const booked = jobs.map(job => {
    const out = -total(job, x => x < 0), back = total(job, x => x > 0), wrecks = sum(job.lost, loss => loss.value)
    return { ...job, out, back, wrecks, net: back - out - wrecks }
  })
  const unexplained = 121800
  const room = [
    { job: 'exchange', ships: 24, each: 88000 },
    { job: 'freight', ships: 40, each: 39000 },
  ]
  const close = ['outer', 'vega']
  const result = sum(booked, job => job.net) - unexplained
  const byKind = Object.groupBy(booked.flatMap(steps), step => step.kind)

  G.lantern = {
    name: 'Lantern',
    ships: sum(booked, job => job.ships),
    jobs: booked,
    unexplained,
    result,
    kinds: { ...Object.fromEntries(Object.entries(byKind).map(([kind, list]) => [kind, sum(list, step => step.total)])), ships: -sum(booked, job => job.wrecks) },
    supply: { from: 'ice', to: 'guests', item: 'water', units: 2850, price: 840 },
    escort: { now: { freight: 128, exchange: 84 }, next: { outer: 138, exchange: 74 } },
    room,
    monday: [
      { job: 'freight', ships: 12, each: 39000 },
      { job: 'exchange', ships: 16, each: 88000 },
      { job: 'outer', ships: 20, each: 60000 },
    ],
    before: {
      plate: 6095, unexplained: 0,
      jobs: {
        exchange: { ships: 48, net: 4467000, wrecks: 1245000 },
        guests: { ships: 38, net: 3794000, wrecks: 0 },
        salvage: { ships: 22, net: 263000, wrecks: 0 },
        freight: { ships: 40, net: 1598000, wrecks: 0 },
        ice: { ships: 30, net: -1322000, wrecks: 0 },
        vega: { ships: 6, net: -278000, wrecks: 0 },
        guard: { ships: 28, net: -2490000, wrecks: 2490000 },
        outer: { ships: 26, net: -3902000, wrecks: 2490000 },
      },
    },
    close,
    pushed: result - sum(booked.filter(job => close.includes(job.id)), job => job.net) + sum(room, spot => spot.ships * spot.each),
    wallet: { opening: 11389000, laps: [1760000, 830000, 1830000, 2610000, 2130000, result], floor: 12000000 },
    goal: { name: 'Second Foundry', price: 48000000 },
  }
  G.settle = (parts, total = Math.round(sum(parts))) => {
    const whole = parts.map(Math.round), left = total - sum(whole), miss = i => (parts[i] - whole[i]) * Math.sign(left)
    for (const i of range(parts.length).toSorted((a, b) => miss(b) - miss(a) || a - b).slice(0, Math.abs(left))) whole[i] += Math.sign(left)
    return whole
  }
  G.steps = steps
  G.trips = week
}
