import { DatabaseSync } from 'node:sqlite'
import { readFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { startupError } from './startup.js'
import { followUp, decide, say, describe, stop, forbidden, slots } from './flow.js'
const live = process.argv.includes('--sandbox'), key = live && (process.env.TMS_KEY || readFileSync('.tms-key', 'utf8').trim())
const db = new DatabaseSync(live ? 'sandbox.sqlite' : 'demo.sqlite')
db.exec('CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, record TEXT)')
const saveQuery = db.prepare('INSERT OR REPLACE INTO cases VALUES (?,?)')
const cases = new Map(db.prepare('SELECT * FROM cases').all().map(r => [r.id, JSON.parse(r.record)]))
const save = c => { saveQuery.run(c.awb, JSON.stringify(c)); cases.set(c.awb, c) }
const minute = 60000
db.exec('CREATE TABLE IF NOT EXISTS config (id INTEGER PRIMARY KEY, value TEXT)')
let config = JSON.parse(db.prepare('SELECT value FROM config WHERE id=1').get()?.value || 'null') || { number: '', delay: 0, upi: true }
const carriers = ['Delhivery Surface', 'BlueDart Express', 'Xpressbees Air', 'Shadowfax', 'Delhivery Air', 'Ecom Express']
const canRemind = c => c.status === 'Waiting' && !c.reminded && c.messages.length === 1 && Date.now() - c.started >= 30 * minute
function start(c) {
    c.status = 'Waiting'; c.activity = Date.now()
    add(c, 'Relay', c.brand + ' ? ' + say(c, 'start'))
}
function summary(c, i) {
    return {
        id: c.awb, name: c.customer.name, phone: '?????? ' + String(c.customer.phone).slice(-4), brand: c.brand,
        reason: c.reason_code, status: c.status, lang: c.lang, time: c.started, updated: c.updated,
        count: c.messages.filter(m => m.from !== 'Customer').length, city: c.address.city, pin: c.address.pincode,
        carrier: c.courier || (!live ? carriers[i % carriers.length] : 'Dellivery TMS'), amount: Number(c.cod_amount) || 0,
        mode: c.payment_mode, preview: c.messages.at(-1)?.text || 'Awaiting outreach', attempt: c.attempt_no,
        outcome: c.outcome, pending: c.pending?.action, eligible: canRemind(c) || c.status === 'Queued', error: c.error
    }
}
function add(c, from, text, time = Date.now()) { c.messages.push({ from, text, time }); c.updated = time }
function init(e, time) {
    let c = { ...e, lang: e.customer.preferred_language || 'en', status: 'Waiting', messages: [], started: time }
    if ([...cases.values()].some(x => x.customer.phone === c.customer.phone && x.status === 'Stopped')) c.status = 'Stopped'
    else if (live && config.delay) { c.status = 'Queued'; c.due = Math.min(time + config.delay * minute, (Date.parse(e.attempted_at) || time) + 29 * minute) }
    else add(c, 'Relay', e.brand + ' · ' + say(c, 'start'), time)
    c.updated = time
    return c
}
let events = readFileSync('data/ndr_events.jsonl', 'utf8').trim().split('\n').map(JSON.parse)
const pins = new Set(events.map(x => x.address.pincode))
if (!live && !cases.size) {
    db.exec('BEGIN')
    events.forEach((e, i) => {
        let t = Date.now() - minute * (i * 4 + 3 + 100 * Math.sin(i / 53)), c = init(e, t)
        let n = (i * 137) % 100
        if (n < 16) { c.status = 'Needs agent'; add(c, 'Customer', 'Can I speak to someone about this delivery?', t + minute) }
        else if (n < 70) {
            let a = e.reason_code === 'COD_NOT_READY' ? 'prepaid' : 'reattempt'
            let d = slots(t)[1]
            add(c, 'Customer', a === 'prepaid' ? 'Send a UPI link please' : d + ' morning', t + minute)
            add(c, 'Relay', say(c, 'ask') + ' · ' + (a === 'prepaid' ? say(c, a) : d + ' ' + say(c, 'morning')), t + 2 * minute)
            add(c, 'Customer', 'Yes', t + 3 * minute)
            add(c, 'Relay', say(c, 'done'), t + (4 + i % 87) * minute)
            c.status = 'Rescued'; c.outcome = a
        } else if (n < 82) { c.status = 'Returned'; c.outcome = 'rto'; add(c, 'Customer', 'Cancel my order', t + minute); add(c, 'Relay', say(c, 'ask') + ' · ' + say(c, 'rto'), t + 2 * minute); add(c, 'Customer', 'Yes', t + 3 * minute); add(c, 'Relay', say(c, 'done'), t + 4 * minute) }
        if (c.updated > Date.now()) c.messages.forEach(m => m.time = c.updated = Math.min(m.time, Date.now()))
        save(c)
    })
    db.exec('COMMIT')
}
let next = 0, connection = live ? 'Connecting' : 'Local simulation'
const sleep = ms => new Promise(r => setTimeout(r, ms))
async function tms(path, body, id) {
    for (let i = 0; i < 4; i++) {
        while (Date.now() < next) await sleep(next - Date.now())
        next = Date.now() + 2100
        try {
            let res = await fetch('https://d2fx6o52qv8n2b.cloudfront.net/v1/' + path, { method: body ? 'POST' : 'GET', headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json', ...(id ? { 'Idempotency-Key': id } : {}) }, body: JSON.stringify(body), signal: AbortSignal.timeout(12000) })
            if (res.ok) return JSON.parse((await res.text()) || '{}')
            if (res.status === 429) next = Math.max(next, Date.now() + 1000 * (Number(res.headers.get('retry-after')) || 60))
            else if (res.status < 500) throw Object.assign(Error('TMS rejected request ' + res.status), { permanent: true })
        } catch (e) { if (e.permanent) throw e }
        await sleep(1000 * 2 ** i)
    }
    throw Error('TMS unavailable')
}
let polling = false, pollTimer
async function poll() {
    if (polling) return
    clearTimeout(pollTimer); polling = true; connection = 'Syncing'
    try {
        let page = 1
        do {
            let r = await tms('ndr?status=open&per_page=50&page=' + page)
            for (let e of r.data) if (!cases.has(e.awb)) save(init(e, Date.now()))
            page = r.next_page; connection = page ? 'Syncing' : 'Connected'
        } while (page)
    } catch { connection = 'Retrying' }
    polling = false; pollTimer = setTimeout(poll, 60000)
}
const paths = { address_update: 'address', prepaid: 'payment-mode', reattempt: 'reattempt', rto: 'rto', opt_out: 'opt-out' }
const busy = new Set()
async function submit(c) {
    if (busy.has(c.awb)) return
    busy.add(c.awb)
    const p = c.job
    try {
        if (live) await tms('shipments/' + encodeURIComponent(c.awb) + '/' + paths[p.action], p.body || {}, c.ndr_id + '-' + p.action)
        if (c.job !== p) return
        c.result = p
        if (p.action === 'address_update') Object.assign(c.address, p.body)
        c.outcome = p.action; c.error = null; c.job = null
        if (c.status !== 'Stopped') {
            c.status = p.action === 'rto' ? 'Returned' : 'Rescued'
            add(c, 'Relay', say(c, 'done'))
        }
    } catch (e) { if (c.job === p) c.error = e.message }
    finally { busy.delete(c.awb); save(c); if (c.job && c.job !== p) submit(c) }
}
const active = ['Waiting', 'Needs agent', 'Agent']
async function act(c, { type, text = '' }) {
    text = text.trim().slice(0, 600)
    if (type === 'retry' && c.job) return submit(c)
    if (type === 'customer' && stop(text) && c.status !== 'Stopped') {
        add(c, 'Customer', text)
        for (let x of cases.values()) if (x.customer.phone === c.customer.phone) { x.status = 'Stopped'; x.pending = null; x.job = { action: 'opt_out' }; save(x); submit(x) }
        return
    }
    if (type === 'outreach') {
        if (c.status === 'Queued') start(c)
        else if (canRemind(c)) { add(c, 'Relay', say(c, 'reminder')); c.reminded = true; c.activity = Date.now() }
        else throw Error('Outreach already sent or ineligible')
        save(c); return
    }
    if (!active.includes(c.status)) throw Error('Conversation locked')
    if (type === 'propose' && ['rto', 'prepaid', 'reattempt'].includes(text)) {
        if (text === 'prepaid' && (c.payment_mode !== 'COD' || !config.upi)) throw Error('Prepaid unavailable')
        c.pending = null; c.status = 'Waiting'; c.activity = Date.now()
        if (text === 'reattempt') add(c, 'Agent', say(c, 'invalid'))
        else {
            c.pending = { action: text, body: text === 'rto' ? { reason: 'Customer confirmed return' } : { mode: 'prepaid' } }
            add(c, 'Agent', say(c, 'ask') + ' ? ' + say(c, text) + '?')
        }
    }
    else if (type === 'take') { c.status = 'Agent'; c.pending = null }
    else if (type === 'release') { c.status = 'Waiting'; c.activity = Date.now() }
    else if (type === 'agent' && c.status === 'Agent' && text && !forbidden.test(text)) add(c, 'Agent', text)
    else if (type === 'customer' && text) {
        add(c, 'Customer', text); c.activity = Date.now()
        if (c.status !== 'Agent') {
            let p = decide(c, text)
            c.pending = null
            if (p.action === 'close_politely') { add(c, 'Relay', say(c, 'end')); c.status = 'Closed' }
            else if (p.action === 'prepaid' && (!config.upi || c.payment_mode !== 'COD')) c.status = 'Needs agent'
            else if (p.confirmed) {
                if (p.action === 'reattempt' && !slots().includes(p.body.date)) add(c, 'Relay', say(c, 'invalid'))
                else { c.job = p; c.status = 'Saving'; save(c); submit(c) }
            } else if (paths[p.action]) {
                let valid = true
                if (p.action === 'address_update') {
                    try { valid = live ? (await tms('pincodes/' + p.body.pincode)).serviceable : pins.has(p.body.pincode) }
                    catch { c.status = 'Needs agent'; save(c); return }
                    if (c.status === 'Stopped') return
                }
                if (valid) { c.pending = p; c.status = 'Waiting'; add(c, 'Relay', say(c, 'ask') + ' · ' + describe(c, p) + '?') }
                else add(c, 'Relay', say(c, 'address'))
            } else {
                add(c, 'Relay', say(c, ['address', 'invalid'].includes(p.action) ? p.action : 'redirect'))
                if (p.action === 'redirect') c.status = 'Needs agent'
            }
        }
    } else throw Error('Check message or takeover status. Refund, discount and free delivery offers are blocked.')
    save(c)
}
setInterval(() => {
    for (let c of cases.values()) if (live || c.activity) {
        if (c.status === 'Queued' && Date.now() >= c.due) { start(c); save(c) }
        let result = followUp(c, Date.now())
        if (result === 'reminder') add(c, 'Relay', say(c, 'reminder'))
        if (result) save(c)
    }
}, 15000)
const locks = new Set()
createServer(async (req, res) => {
    res.setHeader('Cache-Control', 'no-store')
    res.setHeader('Content-Type', 'application/json')
    const send = x => res.end(JSON.stringify(x))
    try {
        if (req.headers.host !== '127.0.0.1:3180' && req.headers.host !== 'localhost:3180') throw Error('Local only')
        if (req.url === '/api') {
            return send({ live, connection, config, slots: slots(), rows: [...cases.values()].map(summary) })
        }
        if (req.method === 'POST' && ['/config', '/sync'].includes(req.url)) {
            if (req.headers['content-type'] !== 'application/json') throw Error('JSON required')
            if (req.url === '/sync') { if (live) poll(); return send({ connection }) }
            let raw = ''; for await (let b of req) { raw += b; if (raw.length > 1000) throw Error('Too long') }
            const { number, delay, upi } = JSON.parse(raw)
            if (typeof number !== 'string' || !/^[+0-9 ()-]{0,22}$/.test(number) || ![0, 5, 10, 15, 20, 25].includes(delay) || typeof upi !== 'boolean') throw Error('Check configuration')
            config = { number, delay, upi }
            db.prepare('INSERT OR REPLACE INTO config VALUES (1,?)').run(JSON.stringify(config))
            return send(config)
        }
        if (req.url.startsWith('/api/')) {
            let c = cases.get(req.url.slice(5))
            if (!c) throw Error('Unknown shipment')
            if (req.method === 'POST') {
                if (req.headers['content-type'] !== 'application/json') throw Error('JSON required')
                let s = ''; req.setEncoding('utf8'); for await (let b of req) { s += b; if (s.length > 5000) throw Error('Too long') }
                if (locks.has(c.awb)) throw Error('Busy, retry shortly')
                locks.add(c.awb); try { await act(c, JSON.parse(s)) } finally { locks.delete(c.awb) }
            }
            return send({ ...c, customer: { name: c.customer.name } })
        }
        let mime = { '/': 'text/html', '/app.js': 'text/javascript', '/style.css': 'text/css' }[req.url]
        if (!mime) { res.writeHead(404); return res.end() }
        res.setHeader('Content-Type', mime + '; charset=utf-8')
        res.end(readFileSync(req.url === '/' ? 'index.html' : req.url.slice(1)))
    } catch (e) { res.statusCode = 400; send({ error: e.message }) }
}).once('error', startupError).listen(3180, '127.0.0.1', () => {
    console.log('Pilot running at http://127.0.0.1:3180  (Ctrl+C to stop)')
    if (live) { poll(); for (let c of cases.values()) if (c.job) submit(c) }
})


