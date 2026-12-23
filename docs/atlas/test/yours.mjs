import assert from 'node:assert/strict'
import { open } from './browser.mjs'

const { browser, base, close } = await open()

const start = async width => {
  const phone = width < 700, context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: 'reduce', hasTouch: phone, isMobile: phone })
  const page = await context.newPage(), errors = []
  page.setDefaultTimeout(5000)
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => message.type() === 'error' && errors.push(message.text()))
  await page.goto(`${base}/index.html#yours`)
  await page.waitForSelector('.yours .sign')
  const press = act => page.locator(`.yours [data-do="${act}"]`).first().click()
  const cell = id => page.locator(`.yours [data-cell="${id}"]`)
  const paste = text => cell('0:job').evaluate((box, text) => {
    const data = new DataTransfer()
    data.setData('text/plain', text)
    box.dispatchEvent(new ClipboardEvent('paste', { clipboardData: data, bubbles: true, cancelable: true }))
  }, text)
  const write = async (id, text) => {
    await cell(id).fill(text)
    await cell(id).press('Tab')
  }
  const look = () => page.evaluate(() => {
    const clean = text => (text ?? '').replace(/\s+/g, ' ').trim(), of = part => clean(document.querySelector(`.yours ${part}`)?.innerText)
    return {
      rows: [...document.querySelectorAll('.yours tbody tr:not([data-new]):has(input)')].map(row => [...row.querySelectorAll('input')].map(box => box.value).join(' ')),
      note: of('.note'), sign: of('.sign'), say: of('.say'), read: of('.roles'),
      labels: [...document.querySelectorAll('.yours .fig-draw svg text')].map(text => clean(text.textContent)),
      wider: document.documentElement.scrollWidth > innerWidth,
    }
  })
  const shows = async wanted => {
    const seen = await look()
    assert.equal(seen.wider, false)
    for (const [key, value] of Object.entries(wanted)) value instanceof RegExp ? assert.match(seen[key], value) : assert.deepEqual(seen[key], value)
  }
  const done = async () => {
    assert.deepEqual(errors, [])
    await context.close()
  }
  return { page, press, paste, write, shows, done }
}

const answers = async width => {
  const { press, paste, write, shows, done } = await start(width)
  await shows({ rows: ['Plates 6 22,900 41,300 0', 'Ore 12 18,400 31,250 0', 'Ice 5 9,800 6,150 0', 'Far run 8 14,700 19,900 12,450'], sign: /^Far run \u22127,250 cr/ })
  await press('clear')
  await paste('Asa, Ore, 1200, 4650, 0, 300')
  await shows({ rows: ['Ore 1 1,200 4,650 0 300'], note: '1 line read, 1 job found.' })
  await paste('Asa, Ore, 1300, 4650, 0, 0')
  await shows({ rows: ['Ore 1 2,500 9,300 0 300'], note: /^Added 1 line\. Asa had answered for Ore before\. .* Count only the new one$/ })
  await press('instead')
  await shows({ rows: ['Ore 1 1,300 4,650 0 0'], note: /^Added 1 line\. Asa\u2019s new answer replaced the old one\. Count both$/ })
  await press('instead')
  await shows({ rows: ['Ore 1 2,500 9,300 0 300'] })
  await press('undo')
  await shows({ rows: ['Ore 1 1,200 4,650 0 300'], note: 'Taken back: the pasted table.' })

  await write('0:ships', '4')
  await paste('Good morning!\nAsa, Ore, 1200, 4650, 0, 300\nEli, Ore, 900, 3000, 0, 0\nUma, Ice, 400, 1100, 0, 0')
  await shows({ rows: ['Ore 5 2,100 7,650 0 300', 'Ice 1 400 1,100 0 0'], note: /^Added 2 lines, 1 was there before\./, read: '' })
  await write('0:ships', '2')
  await paste('Eli, Ice, 300, 900, 0, 0')
  await shows({ rows: ['Ore 1.5 2,100 7,650 0 300', 'Ice 1.5 700 2,000 0 0'], note: /Eli flew two jobs and counts as part of a ship on each\./, labels: ['Ore', '+3,900 a ship', 'Ice', '+867 a ship', '+7,150 cr', 'Your week, 3 ships'] })
  await paste('Eli, Ice, 300, 900, 0, 0')
  await shows({ rows: ['Ore 1.5 2,100 7,650 0 300', 'Ice 1.5 700 2,000 0 0'], note: 'You pasted this before, so nothing was added. Add it again' })
  await press('instead')
  await shows({ rows: ['Ore 1.5 2,100 7,650 0 300', 'Ice 1.5 1,000 2,900 0 0'] })
  await press('undo')

  await press('week')
  await shows({ rows: ['Ore 1.5', 'Ice 1.5'].map(text => `${text}    `) })
  await paste('Asa, Ore, 1000, 4000, 0, 0\nEli, Ore, 900, 3000, 0, 0')
  await shows({ rows: ['Ore 2 1,900 7,000 0 0', 'Ice 1.5    '], note: /^Added 2 lines\. No answer yet from Uma\./, sign: /^Fill in Ice/ })
  await done()
}

const table = (gas, bounty, copper, before, after) => ['Job\tShips\tWent out\tCame back\tLost ships', `Gas\t${gas}\t0`, `Bounty\t${bounty}\t0`, `Copper\t${copper}\t0`, `Wallet before\t${before}`, `Wallet after\t${after}`].join('\n')
const weeks = async width => {
  const { page, press, paste, shows, done } = await start(width)
  const same = '10\t20,000\t18,000', plan = 'You wrote down 2 ships from Gas to Bounty.'
  await press('clear')
  await paste(table(same, '6\t16,000\t58,000', '9\t45,000\t65,000', '100,000', '160,000'))
  await shows({ sign: /^Gas \u22122,000 cr Look here first/, say: 'The wallet agrees.' })
  await page.locator('.yours [data-pick="step:1"]').click()
  await page.locator('.yours .count button').last().click()
  await shows({ sign: /^Move 2 ships \+14,400 cr/ })
  await press('promise')
  await shows({ sign: /Written down\.$/ })
  await press('week')
  await shows({ rows: ['Gas 8', 'Bounty 8', 'Copper 9'].map(text => `${text}   `), note: /the move you wrote down/ })
  await paste(table(same, '6\t16,000\t57,000', '9\t45,000\t65,000', '160,000', '219,000'))
  await shows({ sign: /^Not done yet Gas still has 10 ships, Bounty has 6\. Drop this plan$/, say: new RegExp(`^${plan}`) })
  await press('week')
  await shows({ rows: ['Gas 10', 'Bounty 6', 'Copper 9'].map(text => `${text}   `), note: /The move of 2 ships from Gas to Bounty stays open\./ })
  await paste(table('8\t20,000\t18,400', '8\t16,000\t72,000', '9\t45,000\t65,000', '219,000', '293,400'))
  await shows({ sign: /^The move worked \+15,400 cr Promised: \+14,067 cr\.$/ })
  await press('week')
  await shows({ note: /^A new week, with the same jobs\. Fill in/ })
  await page.reload()
  await page.waitForSelector('.yours .sign')
  await shows({ rows: ['Gas 8', 'Bounty 8', 'Copper 9'].map(text => `${text}   `) })
  await done()
}

try {
  await Promise.all([1440, 390].flatMap(width => [answers(width), weeks(width)]))
  console.log('A manager can keep their own books')
} finally {
  await close()
}
