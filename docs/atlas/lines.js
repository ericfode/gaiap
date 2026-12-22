globalThis.G ??= {}
G.lines = [
  { id: 'run', name: 'Run the faction', tone: 'build', stops: ['today', 'levers', 'make', 'ship', 'wheel', 'goal', 'trust'], names: ['Today', 'Push', 'Make', 'Ships', 'Wheel', 'Goal', 'Trust'] },
  { id: 'jobs', name: 'The week', tone: 'trade', jobs: true, stops: ['job-exchange', 'job-guests', 'job-salvage', 'job-freight', 'job-ice', 'job-vega', 'job-guard', 'job-outer'] },
  { id: 'where', name: 'Where did it go?', tone: 'ink', stops: ['map', 'treatments', 'sources', 'roles', 'border', 'statements'] },
  { id: 'worth', name: 'What is it worth?', tone: 'goods', stops: ['tank', 'recipe', 'worth', 'bid', 'bridge'] },
  { id: 'again', name: 'Can we do it again?', tone: 'trade', stops: ['train', 'walk', 'timetable', 'lowpoint', 'duenote', 'rescue', 'baseline', 'verdicts'] },
  { id: 'right', name: 'Are the books right?', tone: 'short', stops: ['evidence', 'clocks', 'siding', 'stock', 'participants', 'closing', 'pipeline'] },
  { id: 'owners', name: 'Who put the money in?', tone: 'fund', stops: ['capital', 'register'] },
  { id: 'outside', name: 'What can others check?', tone: 'soft', stops: ['surface', 'twins', 'cook', 'authority'] },
]
G.doors = [
  { id: 'today', asks: 'What needs me today?', w: 900, box: [130, 34, 780, 390] },
  { id: 'levers', asks: 'Where do I push?', w: 640, box: [0, 20, 640, 320] },
  { id: 'make', asks: 'What should we make?', w: 760, box: [50, 84, 740, 370] },
  { id: 'ship', asks: 'Should I buy ships?', w: 760, box: [0, 80, 700, 350] },
  { id: 'wheel', asks: 'Does it grow by itself?', w: 760, box: [0, 10, 760, 380] },
  { id: 'goal', asks: 'When can we afford it?', w: 760, box: [100, 140, 640, 320] },
  { id: 'trust', asks: 'Can I trust the books?', w: 880, box: [0, 20, 880, 440] },
  { id: 'job-exchange', asks: 'What did each trip do?', w: 760, box: [0, 30, 780, 390], chip: { state: 'holds', figure: G.num(G.sum(G.lantern.jobs, job => job.trips)), word: 'trips, a line for each' } },
]
