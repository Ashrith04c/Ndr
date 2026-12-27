import assert from 'node:assert/strict'
import vm from 'node:vm'
import { readFileSync } from 'node:fs'
const base = 'http://127.0.0.1:3180'
const get = (path, opts) => fetch(base + path, opts)
const elements = {}
const document = { querySelector: s => elements[s] ??= { showModal() { } } }
const context = vm.createContext({ window: { scrollTo() { } }, setInterval() { }, document, fetch: get, console })
vm.runInContext(readFileSync('app.js', 'utf8').split('setInterval(async')[0].replace(/load\(\)\s*$/, ''), context)
await context.load()
assert.match(elements['#table'].innerHTML, /View Chat/)
for (let i = 0; i < 7; i++) {
    await context.go(i)
    assert.ok(elements['#page'].innerHTML.length > 100)
    if (i === 2) assert.match(elements['#context'].innerHTML, /Shipment Context/)
    if (i === 3 || i === 1) assert.match(elements['#table'].innerHTML, /DLVSAMPLE/)
    if (i === 4) assert.match(elements['#page'].innerHTML, /Rescue Rate by Region/)
    if (i === 6) assert.match(elements['#page'].innerHTML, /Save Configuration/)
}
await context.go(2)
const data = await (await get('/api')).json()
assert.equal(data.live, false)
assert.equal(data.rows.length, 2000)
const [a, b] = data.rows.filter(x => x.status === 'Waiting').slice(-2)
await context.go(1)
for (const s of ['Rescued', 'Pending', 'Contacted', 'RTO']) {
    vm.runInContext("statusFilter='" + s + "';table()", context)
    assert.match(elements['#table'].innerHTML, /View Chat/)
}
vm.runInContext("statusFilter='All';q='no-such-customer';table()", context)
assert.match(elements['#table'].innerHTML, /No matching/)
await context.go(2)
if (process.argv.includes('--read-only')) {
    console.log('Seven views, status filters, search, chat and shipment context passed')
    process.exit(0)
}
assert.equal((await context.api('/config', data.config)).delay, data.config.delay)
assert.equal((await context.api('/sync', {})).connection, 'Local simulation')
assert.equal(data.rows.some(x => /^\d{10}$/.test(x.phone)), false)
await context.openChat(a.id)
assert.match(elements['#conversation'].innerHTML, /Take Over/)
async function send(x, type, text, code = 200) {
    const r = await get('/api/' + x.id, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ type, text }) })
    assert.equal(r.status, code)
    return r.json()
}
assert.equal((await send(a, 'take')).status, 'Agent')
await send(a, 'agent', 'free delivery', 400)
await send(a, 'agent', 'What time works for you?')
await send(a, 'release')
assert.equal((await send(a, 'customer', data.slots[1] + ' morning')).pending.action, 'reattempt')
assert.equal((await send(a, 'customer', 'Yes')).status, 'Rescued')
await send(a, 'customer', 'Yes', 400)
assert.equal((await send(b, 'propose', 'rto')).pending.action, 'rto')
assert.equal((await send(b, 'customer', 'STOP')).status, 'Stopped')
await send(b, 'take', '', 400)
console.log('Demo rendering, takeover, booking, duplicate and opt-out checks passed')




