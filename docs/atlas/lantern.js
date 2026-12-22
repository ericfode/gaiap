globalThis.G ??= {}
G.lantern = {
  name: 'Lantern',
  ships: 312,
  jobs: [
    { id: 'exchange', name: 'Exchange', ships: 64, out: 11831040, back: 21484275, wrecks: 1245000 },
    { id: 'guests', name: 'Guests', ships: 38, out: 6148020, back: 9809680, wrecks: 0 },
    { id: 'salvage', name: 'Salvage', ships: 22, out: 2064000, back: 3111865, wrecks: 0 },
    { id: 'freight', name: 'Freight', ships: 52, out: 3990515, back: 6121130, wrecks: 0 },
    { id: 'idle', name: 'No job', ships: 26, out: 0, back: 0, wrecks: 0 },
    { id: 'ice', name: 'Deep ice', ships: 30, out: 4311890, back: 2940625, wrecks: 0 },
    { id: 'vega', name: 'Vega', ships: 6, out: 900000, back: 600000, wrecks: 0 },
    { id: 'guard', name: 'Guard', ships: 28, out: 0, back: 0, wrecks: 2490000 },
    { id: 'outer', name: 'Outer run', ships: 46, out: 7821235, back: 5287010, wrecks: 4980000 },
  ],
  unexplained: 121845,
  supply: { from: 'ice', to: 'guests', item: 'water', units: 2850, price: 840 },
  room: [
    { job: 'exchange', ships: 24, each: 88000 },
    { job: 'freight', ships: 40, each: 39000 },
  ],
}
