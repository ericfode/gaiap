const channel = c => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
const linear = hex => [1, 3, 5].map(i => channel(parseInt(hex.slice(i, i + 2), 16) / 255))

const named = palette => Object.fromEntries(Object.entries(palette).map(([name, hex]) => [name, linear(hex)]))

export const night = named({
  ground: '#0f1216', zone: '#1c2129', ink: '#f4f4f1', soft: '#a7aeb6', rule: '#363d47',
  trade: '#4c8dff', fund: '#ab7dff', build: '#2fc886', goods: '#ffbf2e', short: '#ff5f57',
})

export const day = named({
  ground: '#ffffff', zone: '#f0f0ec', ink: '#121518', soft: '#5b6168', rule: '#d5d6d1',
  trade: '#0a5cff', fund: '#8238f2', build: '#007f4e', goods: '#ffb300', short: '#cf1f19',
})

export const lamp = [1, 0.66, 0.34]
export const black = [0, 0, 0]
export const dark = night.ground.map(x => x * 0.55)
