globalThis.G ??= {}
{
  const G = globalThis.G
  const { sum } = G

  const format = 'gaiap-report/1'
  const rowsOf = list => list?.rows ?? []
  const cents = text => text == null ? 0 : Number(text)
  const day = ms => new Date(Number(ms)).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', timeZone: 'UTC' })

  const fleet = report => new Set([...rowsOf(report.jobs?.usual), ...rowsOf(report.stuck?.ships), ...rowsOf(report.jobs).flatMap(job => job.ships ?? [])].map(one => one.kind))
  const jobOf = (job, kinds) => {
    const hulls = sum(rowsOf(job.spentOn).filter(one => kinds.has(one.what)), one => cents(one.amount))
    const flown = sum(job.ships ?? [], one => Number(one.ships)), gone = sum(rowsOf(job.lostGoods).filter(one => kinds.has(one.item)), one => Number(one.units))
    const back = cents(job.received), out = cents(job.spent) - hulls, lost = cents(job.lost)
    return { name: job.title ?? job.id, ships: flown > gone ? flown - gone : flown, out, back, lost, kept: cents(job.result) - back + out + lost, hulls, serves: job.verdict === 'serves' }
  }
  const idleOf = report => {
    const ships = sum(rowsOf(report.stuck?.ships), one => Number(one.ships))
    return ships ? [{ name: 'Without work', ships, out: 0, back: 0, lost: 0, kept: 0, hulls: 0 }] : []
  }
  const busy = job => job.ships || ['out', 'back', 'lost', 'kept'].some(key => job[key])
  const others = report => {
    const { rest } = report.jobs
    return rest ? [{ id: `${rest.count} more jobs`, ships: [], ...rest }] : []
  }

  const parse = text => {
    try {
      return JSON.parse(text)
    } catch {
      return null
    }
  }

  G.report = text => {
    if (!/^\s*\{/.test(text)) return null
    const report = parse(text)
    if (!report) return { why: 'This file is cut off or is not a report. Print it again with gaiap report.' }
    if (report.format !== format) return { why: `This is ${report.format ? `a ${report.format} file` : 'no file of the gaiap program'}. The page reads ${format}, which gaiap report prints.` }
    const kinds = fleet(report), all = [...rowsOf(report.jobs), ...others(report)].map(job => jobOf(job, kinds)), jobs = [...all.filter(busy), ...idleOf(report)]
    const { start, end, unexplained } = report.result.credits, before = cents(start), after = cents(end), bought = sum(all, job => job.hulls)
    const beside = after - before + bought - sum(jobs, job => job.back - job.out) - cents(unexplained)
    return {
      jobs: jobs.map(({ hulls, serves, ...job }) => job),
      guards: Object.fromEntries(jobs.map(job => [job.name, !!job.serves])),
      wallet: { before, after, bought, ...beside > 0 && { otherIn: beside }, ...beside < 0 && { otherOut: -beside } },
      from: Number(report.period.fromMs), to: Number(report.period.toMs), name: `${day(report.period.fromMs)} to ${day(report.period.toMs)}`,
      status: report.trust.status,
    }
  }
}
