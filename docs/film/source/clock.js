import timeline from './timeline.json' with { type: 'json' }

export const { length } = timeline

const cues = Object.fromEntries(timeline.cues.map(cue => [cue.id, cue]))

export const says = (id, phrase = 0) => cues[id].phrases[phrase].start
export const said = (id, phrase = cues[id].phrases.length - 1) => cues[id].phrases[phrase].end
