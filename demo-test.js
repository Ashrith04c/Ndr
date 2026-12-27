
process.env.TEST_DEMO = '1'
process.env.DEMO_DB = ':memory:'
const { DB } = await import('./local.js')
const { default: app } = await import('./public-demo/dist/server/index.js')
const { default: assert } = await import('node:assert/strict')
const vm = await import('node:vm')
let cookie = ''
async function get(path, opts = {}) {
    const r = await app.fetch(new Request('https://example.test' + path, { ...opts, headers: { cookie, 'content-type': 'application/json' } }), { DB })
    cookie = r.headers.get('set-cookie')?.split(';')[0] || cookie
    return r
}
const rows = (await(await get('/api')).json()).rows
assert.equal(rows.length, 2000)
assert.equal(rows.filter(r => r.status === 'Rescued').length, 684)
assert.equal(rows.filter(r => r.status === 'Returned').length, 318)
assert.equal(rows.filter(r => r.status === 'Waiting' && !r.pending).length, 580)
const id = rows[1].id
const chat = () => get('/api/' + id).then(r => r.json())
const original = cookie
assert.equal((await chat()).pending.action, 'reattempt')
await get('/api/' + id, { method: 'POST', body: JSON.stringify({ type: 'customer', text: 'Confirm' }) })
assert.equal((await chat()).status, 'Rescued')
cookie = ''
assert.equal((await chat()).status, 'Waiting')
assert.notEqual(original, cookie)
const elements = {}
const document = { querySelector: s => elements[s] ??= {} }
const context = vm.createContext({ window: { scrollTo() { } }, setInterval() { }, document, fetch: get, console })
vm.runInContext((await(await get('/app.js')).text()).split('setInterval(async')[0].trim().replace(/load\(\)$/, ''), context)
await context.load()
assert.match(elements['#table'].innerHTML, /Ananya Sharma/)
assert.match(elements['#page'].innerHTML, /Pending \(418\)/)
for (let i = 0; i < 7; i++) { await context.go(i); assert.ok(elements['#page'].innerHTML.length > 100) }
console.log('Database, tabs, customer confirmation, session isolation and all seven pages passed.')

