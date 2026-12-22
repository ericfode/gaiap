globalThis.G ??= {}
G.lines = [
  { id: 'jobs', name: 'The week', tone: 'trade', jobs: true, stops: ['job-exchange', 'job-guests', 'job-salvage', 'job-freight', 'job-ice', 'job-vega', 'job-guard', 'job-outer'] },
  { id: 'where', name: 'Where did it go?', tone: 'ink', stops: ['map', 'treatments', 'sources', 'roles', 'border', 'statements'] },
  { id: 'worth', name: 'What is it worth?', tone: 'goods', stops: ['tank', 'recipe', 'worth', 'bid', 'bridge'] },
  { id: 'again', name: 'Can we do it again?', tone: 'trade', stops: ['train', 'walk', 'timetable', 'lowpoint', 'duenote', 'rescue', 'baseline', 'verdicts'] },
  { id: 'right', name: 'Are the books right?', tone: 'short', stops: ['evidence', 'clocks', 'siding', 'stock', 'participants', 'closing', 'pipeline'] },
  { id: 'owners', name: 'Who put the money in?', tone: 'fund', stops: ['capital', 'register'] },
  { id: 'outside', name: 'What can others check?', tone: 'soft', stops: ['surface', 'twins', 'cook', 'authority'] },
]
