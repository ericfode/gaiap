globalThis.G ??= {}
{
  const G = globalThis.G
  const sides = {
    n: [0, -1, 'middle'], s: [0, 1, 'middle'], e: [1, 0, 'start'], w: [-1, 0, 'end'],
    ne: [0.8, -0.8, 'start'], nw: [-0.8, -0.8, 'end'], se: [0.8, 0.8, 'start'], sw: [-0.8, 0.8, 'end'],
  }

  const caption = (stop, size) => {
    const [sx, sy, at] = sides[stop.side ?? 'n']
    const reach = (stop.r ?? 10) + 9
    const x = stop.x + sx * (reach + (stop.wide ?? 0) / 2) + (stop.nudge?.[0] ?? 0)
    const y = stop.y + sy * (reach + (stop.tall ?? 0) / 2) + (stop.nudge?.[1] ?? 0)
    const name = stop.wrap ? G.wrap(stop.name, stop.wrap, size, 700) : [stop.name]
    const rows = [...name.map(text => ({ text, size, weight: 700, tone: stop.quiet ? 'soft' : 'ink' })),
      stop.value != null && { text: stop.value, size: stop.big ?? size + 3, weight: 800, tone: 'ink' },
      stop.also && { text: stop.also, size: Math.max(13, size - 1), weight: 500, tone: 'soft' }].filter(row => row && row.text !== '')
    const high = G.sum(rows, row => row.size * 1.16)
    let at0 = sy < 0 ? y - high : sy > 0 ? y : y - high / 2
    return rows.map(row => {
      at0 += row.size * 1.16
      return G.text(x, at0 - row.size * 0.2, row.text, { ...row, at, halo: stop.halo ?? true })
    })
  }

  G.net = ({ stops, tracks = [], trains = [], size = 10, label = 15 }) => {
    const spot = at => typeof at === 'string' ? [stops[at].x, stops[at].y] : at
    const line = track => {
      const points = track.points ?? [track.from, ...(track.via ?? []), track.to].map(spot)
      return G.path(points, { r: track.r ?? 18, by: track.by ?? 0 })
    }
    const named = Object.fromEntries(tracks.map(track => [track.k ?? `${track.from}-${track.to}`, { track, path: line(track) }]))
    const draw = ({ track, path }) => G.track(path.points, { size, r: track.r, ...track, by: 0 })
    return {
      path: k => named[k].path,
      tracks: Object.values(named).map(draw),
      trains: trains.filter(train => train.t > 0 && train.t < 1).map(train => G.train(named[train.on].path, train.t, { tone: named[train.on].track.tone, ...train })),
      stops: Object.entries(stops).map(([k, { x, y, name, side, value, also, nudge, big, quiet, halo, wrap, label: letters, bare, ...look }]) =>
        bare ? null : G.stop(x, y, { ...look, k: `stop-${k}`, label: look.tap && [name, value].filter(Boolean).join(' ') })),
      names: Object.values(stops).map(stop => stop.name && caption(stop, stop.label ?? label)),
      get body() { return [this.tracks, this.trains, this.stops, this.names] },
    }
  }
}
