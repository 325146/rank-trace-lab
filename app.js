const el = (id) => document.getElementById(id)
const names = { word: '单字 / 词', char: '字符片段', fusion: 'RRF 融合' }
const channels = Object.keys(names)
let report,
  current,
  selected,
  average = false

function node(tag, text) {
  const item = document.createElement(tag)
  item.textContent = text
  return item
}

// Connect actual button positions so wrapping, zoom and font changes stay aligned.
function connect() {
  const box = el('flow').getBoundingClientRect()
  const lines = el('connections')
  lines.replaceChildren()
  for (const side of ['word', 'char']) {
    for (const item of el(side).children) {
      const dst = [...el('fusion').children].find((b) => b.dataset.id === item.dataset.id)
      if (!dst) continue
      const a = item.getBoundingClientRect(),
        b = dst.getBoundingClientRect()
      const x = (side === 'word' ? a.right : a.left) - box.left
      const y = a.top + a.height / 2 - box.top
      const endX = (side === 'word' ? b.left : b.right) - box.left
      const endY = b.top + b.height / 2 - box.top
      const mid = (x + endX) / 2
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path')
      path.setAttribute('d', `M${x},${y} C${mid},${y} ${mid},${endY} ${endX},${endY}`)
      const active = item.dataset.id === selected
      path.setAttribute('fill', 'none')
      path.setAttribute('stroke', active ? '#ffcf65' : side === 'word' ? '#80cbff' : '#6ad9d3')
      path.setAttribute('stroke-width', active ? '4' : '2')
      if (active) lines.append(path)
      else lines.prepend(path)
    }
  }
}

function inspect(id) {
  selected = id
  const hit = current.results.find((r) => r.id === id)
  const doc = report.documents.find((r) => r.id === id)
  el('all').value = id
  el('doc').textContent = id.toUpperCase()
  el('grade').textContent = ['无关或未标注', '部分相关', '直接回答'][hit.grade]
  el('grade').toggleAttribute('data-zero', !hit.grade)
  el('title').textContent = doc.title
  el('body').textContent = doc.text
  el('evidence').replaceChildren()
  const terms = []
  for (const key of ['word', 'char']) {
    const { rank, score, terms: matched } = hit[key]
    const block = node('section', ''),
      row = node('div', '')
    row.className = 'row'
    row.append(
      node('b', names[key]),
      node('span', rank ? '#' + rank + ' · ' + score.toFixed(4) : '未命中'),
    )
    const match = node('span', matched.join(' · ') || '该路不计分')
    match.className = 'match'
    block.append(row, match)
    el('evidence').append(block)
    terms.push(rank ? '1/' + (report.rrf_k + rank) : '0')
  }
  el('place').textContent = hit.fusion.rank ? '#' + hit.fusion.rank : '未命中'
  el('score').textContent = terms.join(' + ') + ' ≈ ' + (hit.fusion.score ?? 0).toFixed(5)
  for (const b of el('flow').querySelectorAll('button'))
    b.setAttribute('aria-pressed', b.dataset.id === id)
  connect()
}

function metrics() {
  const values = average ? report.metrics : current.metrics
  el('metrics').replaceChildren()
  for (const key of channels) {
    const row = node('tr', ''),
      title = node('th', names[key])
    title.scope = 'row'
    row.append(title)
    for (const metric of ['mrr', 'ndcg', 'recall'])
      row.append(node('td', values[key][metric].toFixed(4)))
    el('metrics').append(row)
  }
  el('scope').textContent = average
    ? `${report.queries.length} 条查询的平均值，仅代表这组数据。`
    : '本条查询 · 依据样例中的相关性标注。'
  el('toggle').textContent = average ? '查看本条查询 →' : `对比全部 ${report.queries.length} 条的平均值 →`
}

function showQuery(q) {
  current = q
  if (location.hash !== '#' + encodeURIComponent(q.id)) history.replaceState(null, '', '#' + encodeURIComponent(q.id))
  el('query').value = q.id
  for (const b of document.querySelectorAll('[data-query]'))
    b.setAttribute('aria-pressed', b.dataset.query === q.id)
  el('all').replaceChildren(
    ...q.results.map((d) => new Option(d.id.toUpperCase() + ' · ' + d.title, d.id)),
  )
  for (const key of channels) {
    const list = el(key)
    list.replaceChildren()
    const hits = q.results.filter((d) => d[key].rank).sort((a, b) => a[key].rank - b[key].rank)
    for (const doc of hits.slice(0, report.k)) {
      const button = node('button', '')
      const position = '#' + doc[key].rank
      button.dataset.id = doc.id
      button.setAttribute(
        'aria-label',
        names[key] + ' ' + position + ' ' + doc.id + ' ' + doc.title,
      )
      button.append(
        node('b', position),
        node('span', key === 'fusion' ? doc.title : doc.id.toUpperCase()),
      )
      button.onclick = () => inspect(doc.id)
      list.append(button)
    }
    if (!hits.length) list.append(node('small', '未命中'))
  }
  metrics()
  inspect(q.results[0].id)
}

async function init() {
  const response = await fetch('demo.json')
  if (!response.ok) throw new Error('Cannot load demo data')
  report = await response.json()
  const rows = Math.min(report.k, report.documents.length)
  el('flow').style.setProperty('--rows', rows)
  for (const label of document.querySelectorAll('.limit')) label.textContent = report.k
  el('offset').textContent = report.rrf_k
  if (!['q12', 'q02', 'q14'].every(id => report.queries.some(q => q.id === id)))
    el('shortcuts').remove()
  el('message').hidden = true
  el('app').hidden = false
  const queries = report.queries
  const select = (id) => showQuery(queries.find((q) => q.id === id) ?? queries[0])
  el('query').replaceChildren(...queries.map((q) => new Option(q.query, q.id)))
  el('query').onchange = (e) => select(e.target.value)
  el('all').onchange = (e) => inspect(e.target.value)
  el('next').onclick = () => showQuery(queries[(queries.indexOf(current) + 1) % queries.length])
  el('toggle').onclick = () => {
    average = !average
    metrics()
  }
  for (const button of document.querySelectorAll('[data-query]'))
    button.onclick = () => select(button.dataset.query)
  function readHash() {
    try { return decodeURIComponent(location.hash.slice(1)) || 'q12' }
    catch { return 'q12' }
  }
  select(readHash())
  window.onhashchange = () => select(readHash())
  new ResizeObserver(connect).observe(el('flow'))
}

init().catch((error) => {
  el('app').hidden = true
  el('message').hidden = false
  el('message').textContent = '请通过本地 HTTP 服务打开页面，并检查 demo.json。'
  console.error(error)
})
