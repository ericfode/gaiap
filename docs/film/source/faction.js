export const station = { name: 'Aurora', guests: 4, price: 13, units: 4, cost: 10, tomorrow: 14 }

export const faction = {
  name: 'Lantern',
  light: 10000,
  owners: 31000000,
  routes: [
    { name: 'Exchange', spent: 11831040, returned: 21484275 },
    { name: 'Guests', spent: 6148020, returned: 9809680 },
    { name: 'Freight', spent: 3990515, returned: 6121130 },
    { name: 'Salvage', spent: 2064000, returned: 3111865 },
    { name: 'Vega', spent: 900000, returned: 600000 },
    { name: 'Outer run', spent: 7821235, returned: 5287010 },
    { name: 'Deep ice', spent: 4311890, returned: 2940625 },
  ],
  lost: 8715000,
  away: 6637750,
  unknown: 121845,
  kept: { cash: 9540235, stock: 8348055, ships: 9925000 },
  jobs: [
    { name: 'Exchange', ships: 64, wrecks: [1245000] },
    { name: 'Guests', ships: 38 },
    { name: 'Freight', ships: 52 },
    { name: 'Salvage', ships: 22 },
    { name: 'No job', ships: 26 },
    { name: 'Vega', ships: 6 },
    { name: 'Deep ice', ships: 30 },
    { name: 'Guard', ships: 28, wrecks: [2490000], shields: true },
    { name: 'Outer run', ships: 46, wrecks: [2490000, 2490000] },
  ],
  water: { from: 'Deep ice', to: 'Guests', units: 2850, price: 840 },
  plan: {
    close: ['Vega', 'Outer run'],
    idle: { name: 'No job', ships: 12 },
    room: [{ name: 'Exchange', ships: 24, each: 88000 }, { name: 'Freight', ships: 40, each: 39000 }],
  },
  wallet: { holds: 24000000, stays: 12000000, foundry: 48000000 },
}
