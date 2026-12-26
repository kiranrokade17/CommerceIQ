// warehouse.monthly where comparable, Feb 2017 through Jul 2018, in chronological order.
// Columns are delivered merchandise in centavos, all orders and delivered orders.
const rows = [
  [23422340, 1780, 1653],
  [35919885, 2682, 2546],
  [34066968, 2404, 2303],
  [48933825, 3700, 3546],
  [42192337, 3245, 3135],
  [48160452, 4026, 3872],
  [55469970, 4331, 4193],
  [60739967, 4285, 4150],
  [64824765, 4631, 4478],
  [98776537, 7544, 7289],
  [72603319, 5673, 5513],
  [92464500, 7269, 7069],
  [82643713, 6728, 6555],
  [95335625, 7211, 7003],
  [97353409, 6939, 6798],
  [97754469, 6873, 6749],
  [85607786, 6167, 6099],
  [86795346, 6292, 6159],
]
const metrics = ['GMV', 'Total orders', 'Delivered orders']
const month = (i) =>
  new Date(2017, i + 1, 1).toLocaleDateString('en-US', {
    month: 'short',
    year: 'numeric',
  })
const show = (v, k) =>
  k === 0
    ? 'R$' + (v / 100).toLocaleString('en-US', { minimumFractionDigits: 2 })
    : v.toLocaleString('en-US')
const $ = (selector) => document.querySelector(selector)
let count = 6,
  metric = 0,
  selected = rows.length - 1

function choose(i) {
  selected = i
  $('#detail').textContent =
    month(i) + ' · ' + metrics[metric] + ' · ' + show(rows[i][metric], metric)
  for (const bar of $('#bars').children)
    bar.setAttribute('aria-pressed', Number(bar.dataset.i) === i)
}

const cards = metrics.map((name, k) => {
  const card = document.createElement('button')
  card.append(name, document.createElement('b'))
  card.onclick = () => {
    metric = k
    render()
  }
  $('.cards').append(card)
  return card
})

function render() {
  const first = rows.length - count
  const period = rows.slice(first)
  for (const button of $('#periods').children)
    button.setAttribute('aria-pressed', Number(button.dataset.n) === count)
  cards.forEach((card, k) => {
    card.setAttribute('aria-pressed', k === metric)
    card.querySelector('b').textContent = show(
      period.reduce((sum, r) => sum + r[k], 0),
      k,
    )
  })
  $('#first').textContent = month(first)
  const max = Math.max(...period.map((r) => r[metric]))
  $('#bars').replaceChildren(
    ...period.map((row, index) => {
      const i = first + index
      const bar = document.createElement('button')
      const fill = document.createElement('i')
      fill.style.height = (100 * row[metric]) / max + '%'
      bar.append(fill)
      bar.dataset.i = i
      bar.setAttribute(
        'aria-label',
        month(i) + ' ' + metrics[metric] + ' ' + show(row[metric], metric),
      )
      bar.onclick = () => choose(i)
      return bar
    }),
  )
  choose(Math.max(selected, first))
}
for (const button of $('#periods').children)
  button.onclick = () => {
    count = Number(button.dataset.n)
    render()
  }
for (const button of $('#views').children)
  button.onclick = () => {
    for (const item of $('#views').children)
      item.setAttribute('aria-pressed', item === button)
    const src = button.dataset.view + '.png'
    $('.preview').src = src
    $('.preview').alt = 'CommerceIQ ' + button.textContent + ' screenshot'
    $('#zoom').href = src
  }
const owner = location.hostname.match(/^([a-z0-9-]+)\.github\.io$/i)?.[1]
const project = location.pathname.split('/')[1]
if (owner && /^[a-z0-9_-]+$/i.test(project)) {
  $('#source').href = 'https://github.com/' + owner + '/' + project
  $('#source').hidden = false
}
render()
