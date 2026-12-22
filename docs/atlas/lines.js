globalThis.G ??= {}
G.lines = [
  { id: 'run', name: 'The week', tone: 'build', stops: ['levers', 'ship', 'today', 'make', 'wheel', 'goal', 'trust'], names: ['Prices', 'Ships', 'Today', 'Make', 'Wheel', 'Goal', 'Trust'] },
  { id: 'jobs', name: 'The week', tone: 'trade', jobs: true, stops: ['job-exchange', 'job-guests', 'job-salvage', 'job-freight', 'job-ice', 'job-vega', 'job-guard', 'job-outer'] },
  { id: 'where', name: 'Where did it go?', tone: 'ink', stops: ['map', 'treatments', 'sources', 'roles', 'border', 'statements'] },
  { id: 'worth', name: 'What is it worth?', tone: 'goods', stops: ['tank', 'recipe', 'worth', 'bid', 'bridge'] },
  { id: 'again', name: 'Can we do it again?', tone: 'trade', stops: ['train', 'walk', 'timetable', 'lowpoint', 'duenote', 'rescue', 'baseline', 'verdicts'] },
  { id: 'right', name: 'Are the books right?', tone: 'short', stops: ['evidence', 'clocks', 'siding', 'stock', 'participants', 'closing', 'pipeline'] },
  { id: 'owners', name: 'Who put the money in?', tone: 'fund', stops: ['capital', 'register'] },
  { id: 'outside', name: 'What can others check?', tone: 'soft', stops: ['surface', 'twins', 'cook', 'authority'] },
]
G.orders = ['job-outer', 'levers', 'ship', 'today', 'make']
G.checks = [
  { id: 'wheel', asks: 'Does it grow by itself?', w: 760, box: [0, 10, 760, 380] },
  { id: 'goal', asks: 'When can we afford it?', w: 760, box: [100, 140, 640, 320] },
  { id: 'trust', asks: 'Can I trust the books?', w: 880, box: [0, 20, 880, 440] },
]
