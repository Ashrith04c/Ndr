
const $ = s => document.querySelector(s)
const esc = v => String(v ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;')
const paths = [
    'M4 4h6v6H4z M14 4h6v6h-6z M4 14h6v6H4z M14 14h6v6h-6z',
    'M2 3h20v5H2z M4 8v12h16V8M10 12h4',
    'M2 3h15v11H6l-4 3zM21 8v13l-4-4H9',
    'M1 5h13v11H8M4 16H1V5M14 9h5l4 5v2h-2M14 16h3M8 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0M21 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
    'M6 20V10h2v10zM11 20V4h2v16zM16 20v-6h2v6z',
    'M5 6h14v13H5zM12 6V3h-2M2 11v3m20-3v3M9 10v1m6-1v1M9 15h6',
    'M9 4l1-2h4l1 2 2 1 2-.2 2 3-1 2v4l1 2-2 3-2-.2-2 1-1 2h-4l-1-2-2-1-2 .2-2-3 1-2v-4l-1-2 2-3 2 .2zM16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
    'M4 3h16v18H4zM15 3v18',
    'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M9 9a3 3 0 1 1 4 3q-1 1-1 2M12 17v.1',
    'M4 5h16v16H4zM8 2v5M16 2v5M4 10h16',
    'M4 18h16l-2-3V9a6 6 0 0 0-12 0v6zM12 3V1M11 21h2',
    'M12 3v12m-5-5 5 5 5-5M5 16v4h14v-4',
    'M14 2 5 14h6l-1 8 9-12h-6z',
    'M16 10a6 6 0 1 1-12 0 6 6 0 1 1 12 0M15 15l6 6',
    'M7 4v5H2m15 11v-5h5M3 9a9 9 0 0 1 16-3M21 15a9 9 0 0 1-16 3',
    'M3 3l18 9-18 9 3-9zM6 12h9']
const icon = i => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[i]}"/></svg>`
const titles = ['Overview', 'NDR Management', 'Live Conversations', 'Shipments', 'Analytics & Reports', 'AI Agent Performance', 'Settings']
const desc = ['Monitor delivery failures, recovery outcomes, and agent workload.', 'Track failed COD shipments, inspect AI WhatsApp resolutions, and sync TMS updates.', 'Monitor multilingual AI WhatsApp chats and step in when needed.', 'Live COD shipment pipeline and carrier TMS synchronization across courier partners.', 'COD value protected, estimated RTO cost avoidance, and brand-level recovery benchmarks.', 'Review automation outcomes, escalations, and language coverage.', 'Configure TMS courier integrations, WhatsApp Business API, and AI outreach rules.']
const reasons = { CUSTOMER_NOT_REACHABLE: 'Phone Unreachable', CUSTOMER_REFUSED: 'Customer Refused', FUTURE_DELIVERY_REQUESTED: 'Customer Unavailable', ADDRESS_ISSUE: 'Incomplete Address', COD_NOT_READY: 'COD Cash Not Ready' }
const outcomes = { reattempt: 'Re-attempt Scheduled', prepaid: 'Payment Link Requested', address_update: 'Address Updated', rto: 'RTO Initiated', opt_out: 'Opted Out' }
const langs = { te: 'Telugu', bn: 'Bengali', mr: 'Marathi', en: 'English', hi: 'Hindi', ta: 'Tamil', hinglish: 'Hinglish' }
const fmt = n => n.toLocaleString('en-IN'), money = n => '₹' + fmt(n), pct = (n, d) => d ? (100 * n / d).toFixed(1) + '%' : '—'
const stamp = (t, o) => new Date(t).toLocaleString('en-US', { timeZone: 'Asia/Kolkata', ...o })
const day = t => new Date(t + 19800000).toISOString().slice(0, 10)
const short = t => stamp(t, { month: 'short', day: 'numeric' }), clock = t => stamp(t, { hour: 'numeric', minute: '2-digit' })
function age(t) { let m = Math.max(0, Math.floor((Date.now() - t) / 60000)); return m < 60 ? m + 'm' : m < 1440 ? Math.floor(m / 60) + 'h' : Math.floor(m / 1440) + 'd' }
const active = x => ['Waiting', 'Awaiting reattempt', 'Agent', 'Needs agent'].includes(x.status)
const state = x => ({ 'Awaiting reattempt': 'Pending', Returned: 'RTO', Waiting: x.pending ? 'Pending' : 'Contacted', 'Needs agent': 'Pending', Agent: 'Pending', Queued: 'Pending', Saving: 'Pending' })[x.status] || x.status
const badge = (x, t = x.status === 'Awaiting reattempt' ? x.status : state(x)) => `<span class="pill ${state(x)}">${esc(t)}</span>`
const info = x => x.caption || (x.error ? 'Sync failed' : outcomes[x.outcome] || ({ 'Needs agent': 'Agent requested', Agent: 'Agent handling', Saving: 'Syncing with TMS', Queued: 'Awaiting outreach', Waiting: x.pending ? 'Awaiting confirmation' : 'Awaiting customer reply' })[x.status] || x.status)
const selected = new Set()
let data, rows = [], tab = 1, q = '', filter = '', statusFilter = 'All', page = 0, chatId = '', chatFilter = 0, chatPage = 0, until = day(Date.now()), since = day(Date.now() - 30 * 86400000), version = 0, report = [], toastTimer
async function api(path, body) {
    const r = await fetch(path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {})
    const v = await r.json(); if (!r.ok) throw Error(v.error || v.detail || "Request failed"); return v
}
function notify(t) { $('#notice').textContent = t; clearTimeout(toastTimer); toastTimer = setTimeout(() => $('#notice').textContent = '', 4000) }
function popup(title, html) { $('#content').innerHTML = `<div class="between"><h2>${title}</h2><button onclick="closePop()">Close ×</button></div>${html}`; $('dialog').showModal() }
function closePop() { $('dialog').close() }
function dates() { popup('Date range', `<form onsubmit="event.preventDefault();applyDates()"><label>From<input type="date" required id="start" value="${since}"></label><label>Through<input type="date" required id="end" value="${until}"></label><button class="primary">Apply dates</button></form>`) }
function applyDates() { if ($('#start').value > $('#end').value) return notify('Check the date range'); if (tmsView()) feedDates = true; since = $('#start').value; until = $('#end').value; closePop(); go(tab) }
function help() { popup('Help & Support', '<p>Open NDR Management and choose View Chat. Simulate a customer reply with a date and slot, then confirm. Take over to pause automated responses.</p><p>One reminder is allowed after 30 minutes. STOP locks messaging. Rescued means a fix was recorded. Delivery is unverified.</p><p>Demo carriers and chat histories are simulated. The sandbox uses the Dellivery TMS. WhatsApp delivery is not connected.</p>') }
function alerts() {
    if (tmsView() && ops) return popup('TMS notifications', '<p>' + ops.totals.escalated + ' conversations escalated · ' + ops.totals.review + ' shipments need verification.</p><button onclick="closePop();go(2,\'\',2)">View escalations</button>')
    popup('Notifications', `<p>${rows.filter(x => x.status === 'Needs agent').length} conversations need an agent.</p><p>${rows.filter(x => x.error).length} shipment updates need attention.</p><button onclick="closePop();go(2,'',2)">View escalations</button>`)
}
async function go(i, id = '', group = 0) {
    if (tab !== i) { feedPage = 0; feedQuery = feedReason = ''; feedGroup = 'Open' }
    tab = i; page = chatPage = 0; chatFilter = group; chatId = id; q = filter = ''; statusFilter = 'All'; selected.clear(); window.scrollTo(0, 0); return render()
}
async function load() {
    try { data = await api('/api'); if (tmsView()) ops = await getOps().catch(() => null); await render() } catch (e) { notify(e.message) }
}



let ops, refreshing = false
const tmsView = () => !!data?.tmsFeed && showSandbox
const duration = seconds => seconds == null ? '—' : seconds < 60 ? seconds + 's' : seconds < 3600 ? Math.floor(seconds / 60) + 'm' : Math.floor(seconds / 3600) + 'h ' + Math.floor(seconds % 3600 / 60) + 'm'
const percent = g => g.rescuePercent == null ? '—' : g.rescuePercent + '%'
function updateSync(f) {
    const badge = $('header .pill')
    if (!badge) return
    const mode = f?.state || 'Offline'
    badge.className = 'pill ' + (mode === 'Synced' ? 'Rescued' : ['Offline', 'Failed'].includes(mode) ? 'RTO' : 'Pending')
    badge.textContent = (data.readOnlyTms ? 'Training TMS · Read only · ' : data.hosted ? 'Shared sandbox · ' : 'TMS · ') + mode
    badge.title = f?.updated ? 'Last successful import ' + stamp(f.updated, { dateStyle: 'short', timeStyle: 'medium' }) : 'Waiting for a completed import'
    if ($('#syncSetting')) $('#syncSetting').textContent = mode
    if ($('#opsLast')) $('#opsLast').textContent = (f?.updated ? 'Last import ' + short(f.updated) + ' · ' + clock(f.updated) : 'Waiting for first import') + (mode === 'Syncing' ? ' · ' + fmt(f.count) + ' scanned' : '')
}
async function getOps() {
    const range = feedDates ? '?start=' + since + '&end=' + until : ''
    return api('/tms/metrics' + range)
}
function indicators(m) {
    ops = m
    data.tmsFeed = m.sync
    data.tmsChatCount = m.activeChats
    $('nav em').textContent = m.activeChats
    updateSync(m.sync)
    const bell = $('.bell')
    if (bell) {
        bell.querySelector('i')?.remove()
        if (m.totals.review + m.totals.escalated) bell.insertAdjacentHTML('beforeend', '<i></i>')
    }
}
function operationsPage(m) {
    const t = m.totals, overview = tab === 0, perf = tab === 5
    const key = overview ? 'reason' : perf ? 'lang' : 'brand'
    const field = overview ? 'Failure Reason' : perf ? 'Language' : 'D2C Brand'
    const breakdown = m.groups[key].map(g => [overview ? reasons[g.label] || g.label : perf ? langs[g.label] || g.label : g.label, g.total, g.resolved, g.rescued, percent(g), g.cod]).sort((a, b) => b[3] - a[3] || b[1] - a[1])
    const labels = [field, 'NDRs', 'Resolved', 'Rescued', 'Rescue Rate', 'COD Protected']
    const highlights = overview ? [
        ['Total NDRs', fmt(t.total), 'Latest attempt per shipment'],
        ['Resolved shipments', fmt(t.resolved), fmt(t.rescued) + ' rescued · ' + fmt(t.returned) + ' returned'],
        ['Rescue rate', percent(t), 'Rescued shipments ÷ all NDRs'],
        ['Customers contacted', fmt(t.contacted), 'Unique WhatsApp recipients reached'],
        ['Sandbox outreach', fmt(t.simulated), fmt(t.responded) + ' shipments with simulated replies'],
        ['Median resolution time', duration(t.medianSeconds), fmt(t.timed) + ' resolutions with timestamps']
    ] : perf ? [
        ['AI active', fmt(t.active), 'Open automated conversations'],
        ['Escalated', fmt(t.escalated), 'Waiting for or handled by an operator'],
        ['Needs verification', fmt(t.review), 'Pending or uncertain TMS writes'],
        ['Sandbox outreach', fmt(t.simulated), 'Shipments with simulated conversations'],
        ['Response rate', pct(t.responded, t.simulated), 'Simulated customer responses'],
        ['Opted out', fmt(t.stopped), 'Messaging stopped']
    ] : [
        ['COD value protected', money(t.cod), 'Verified fixes · collection unconfirmed'],
        ['Estimated RTO cost avoided', money(t.estimatedAvoided), fmt(t.rescued) + ' rescues × ' + money(t.rate) + ' assumed freight'],
        ['Median resolution time', duration(t.medianSeconds), fmt(t.timed) + ' of ' + fmt(t.resolved) + ' resolutions timed'],
        ['Rescue rate', percent(t), fmt(t.rescued) + ' of ' + fmt(t.total) + ' shipments'],
        ['Returns confirmed', fmt(t.returned), 'Recorded by the TMS'],
        ['Payments pending', fmt(t.paymentPending), 'Excluded from rescues']
    ]
    report = [['TMS sandbox', 'Value'], ['NDRs', t.total], ['Contacted via WhatsApp', t.contacted], ['Sandbox outreach', t.simulated], ['Resolved', t.resolved], ['Rescued', t.rescued], ['Rescue rate', percent(t)], ['Median resolution seconds', t.medianSeconds ?? ''], ['COD protected INR', t.cod], ['Estimated RTO avoided INR', t.estimatedAvoided], ['Freight assumption INR', t.rate], [], labels, ...breakdown]
    const cities = [...m.groups.city].sort((a, b) => b.total - a.total).slice(0, 8)
    return `<div class="between bar"><p id="opsLast"></p><div class="tools"><button onclick="go(1)">View NDRs</button>${tab === 4 ? '<button onclick="schedule()">Schedule Report</button>' : ''}<button class="primary" onclick="downloadCSV()">${icon(11)}Export Report</button></div></div>
    <div class="opsCards">${cards(highlights)}</div><div class="reports"><article><div class="pad"><h2>Recovery by ${field}</h2><p>Verified outcomes for the selected NDR dates</p></div>${grid(labels, breakdown.map(([k, n, d, r, rate, v]) => ['<b>' + esc(k) + '</b>', n, d, r, rate, money(v)]))}</article>
    <article class="regions"><h2>Rescue rate by city</h2><small>Top cities by shipment count</small>${cities.map(g => `<div class="region"><div class="between">${esc(g.label)}<span>${percent(g)}</span></div><div class="track"><div style="width:${g.rescuePercent || 0}%;background:#10b981"></div></div></div>`).join('')}</article></div>`
}
function tmsDates() {
    const btn = $('header .tools button')
    if (!feedDates) btn.innerHTML = icon(9) + 'All dates'
    btn.onclick = () => { dates(); $('#content form').insertAdjacentHTML('beforeend', '<button type="button" onclick="feedDates=false;closePop();render()">All dates</button>') }
}

let showSandbox = true, feedPage = 0, feedQuery = '', feedReason = '', feedGroup = 'Open', feedDates = false
let feedGroups = {}, feedMatches = []

const deskMode = () => !!data?.tmsFeed && showSandbox && tab === 2
async function startOutreach(btn) {
    if (sending) return
    sending = true
    btn.disabled = true
    btn.textContent = 'Checking TMS…'
    try {
        const chat = await api('/tms/chats', { ndr: btn.dataset.ndr })
        if ([1, 3].includes(tab) && showSandbox) await go(2, chat.id)
    } catch (e) { notify(e.message); btn.disabled = false; btn.textContent = 'Trigger AI Outreach' }
    finally { sending = false }
}
async function deskInbox() {
    const token = version
    $('header .tools button').hidden = true
    $('header p').textContent = 'Simulate customer replies here. Confirmations update the TMS sandbox. No WhatsApp messages are sent.'
    try {
        const list = await api('/tms/chats')
        if (token !== version) return
        rows = list
        $('nav em').textContent = rows.filter(active).length
        await chats()
        if (!rows.length) $('#conversation').innerHTML = '<div class="pad"><h2>No TMS conversations yet</h2><p>Open an NDR and trigger AI outreach to start a chat.</p><button class="primary" onclick="go(1)">Open NDR Management</button></div>'
    } catch (e) { notify(e.message) }
}
let deskRevision
async function deskOpen(id, body) {
    if (sending && body) return
    const token = ++version
    const path = '/tms/chats/' + encodeURIComponent(id)
    if (body) {
        sending = true
        for (const el of document.querySelectorAll('.chat button,.composer input,.composer select')) el.disabled = true
        $('#deskProgress').textContent = body.event === 'verify' ? 'Reading TMS…' : 'Processing request…'
    }
    try {
        const c = await api(path, body ? { ...body, revision: deskRevision } : undefined)
        if (token !== version || !deskMode()) return
        const idx = rows.findIndex(x => x.id === id)
        if (idx < 0) return
        rows[idx] = c
        rows.sort((a, b) => b.updated - a.updated)
        chatId = id
        deskRevision = c.revision
        inbox()
        $('nav em').textContent = rows.filter(active).length
        $('.groups').innerHTML = ['All', 'AI Active', 'Escalated'].map((label, i) => `<button class="${chatFilter === i ? 'primary' : ''}" onclick="chatFilter=${i};chatId='';chatPage=0;chats()">${label} (${rows.filter(groups[i]).length})</button>`).join('')
        const agent = c.takeover, editable = active(c) && !data.readOnlyTms
        const buttons = c.options.map(o => `<button type="button" class="mini" data-option="${esc(o.id)}" onclick="deskAction('message','',this.dataset.option)">${esc(o.label)}</button>`).join('')
        const pending = c.pending || c.result || (c.requested ? { action: c.requested.action, body: Object.fromEntries(Object.entries(c.requested).filter(([k]) => !['action', 'day_offset'].includes(k))) } : null)
        const details = pending ? [pending.action.replaceAll('_', ' '), ...Object.values(pending.body)].join(' · ') : 'No preference yet'
        const messages = c.messages.map(m => `<div class="bubble ${m.from}"><div class="between"><b>${m.from === 'Customer' ? esc(c.name) : m.from === 'Agent' ? 'Operations Agent' : 'Dellivery Assistant'}</b><small>${clock(m.time)}</small></div>${esc(m.text)}</div>`).join('')
        $('#conversation').innerHTML = `<div class="person"><div class="tools"><span class="avatar">${esc(c.name.split(' ').map(t => t[0]).join('').slice(0, 2))}</span><div><b>${esc(c.name)}</b> ${badge(c)}<p>${esc(langs[c.lang] || c.lang)} · Simulated customer</p></div></div>
            ${editable ? `<button onclick="deskAction('${agent ? 'release' : 'take'}')">${agent ? 'Resume automation' : 'Take Over from AI'}</button>` : ''}</div>
            <div class="thread"><small class="event">${esc(c.awb)} · ${esc(reasons[c.reason] || c.reason)}</small>${messages}</div>
            ${editable ? `<form class="composer" onsubmit="event.preventDefault();deskAction($('#role').value,$('#msg').value)">
            ${c.pending ? '<small>Confirming this request writes to the TMS sandbox.</small>' : ''}
            <div class="tools" style="flex-wrap:wrap">${agent ? '' : buttons}</div>
            <div class="tools"><select id="role" aria-label="Message sender"><option value="message">Customer</option>${agent ? '<option value="operator" selected>Agent</option>' : ''}</select>
            <input id="msg" required maxlength="600" placeholder="Type a message…"><button class="primary">Send ${icon(15)}</button></div></form>` : ''}`
        const receipt = c.receipt
        const payment = receipt?.mode === 'PREPAID_PENDING' ? 'Link sent · payment pending' : receipt?.mode || c.mode
        const events = c.timeline.map(e => `<p>${clock(e.now * 1000)} · ${esc(e.event)} · ${esc(e.step.replaceAll('_', ' '))}</p>`).join('')
        const remote = (receipt?.events || []).map(e => `<p>${esc(e.at)} · ${esc(e.event)}</p>`).join('')
        $('#context').innerHTML = `<h2>Shipment Context</h2><code>${esc(c.awb)}</code><hr>
            ${[['D2C Brand', c.brand], ['Payment', payment === 'COD' ? money(c.amount) + ' COD' : payment], ['City', c.city], ['Attempts', c.attempt], ['TMS write', c.tms.replaceAll('_', ' ')], ['Verification', (c.verification || '—').replaceAll('_', ' ')], ['Read-back', receipt?.status || c.currentStatus || '—']].map(([k, v]) => `<div class="pair"><p>${k}</p><span>${esc(v)}</span></div>`).join('')}
            <div class="pref"><small>Customer preference</small>${esc(details)}</div>
            ${c.tms === 'unverified' ? '<p>Write unverified. Check the TMS timeline before any further action.</p>' : ''}
            <button data-ndr="${esc(c.ndr)}" onclick="shipmentTimeline(this.dataset.ndr)">Shipment timeline</button>
            <details><summary>Chat activity (${c.timeline.length})</summary>${events}${remote ? '<hr><b>TMS events</b>' + remote : ''}</details>
            <div class="actions"><small id="deskProgress" role="status"></small><button onclick="deskAction('verify')">Check TMS status</button><button onclick="go(1)">Back to NDRs</button></div>`
        $('.thread').scrollTop = 999999
    } catch (e) { notify(e.message || 'Could not load TMS conversation') }
    finally {
        if (body) {
            sending = false
            for (const el of document.querySelectorAll('.chat button,.composer input,.composer select')) el.disabled = false
            if ($('#deskProgress')) $('#deskProgress').textContent = ''
        }
    }
}

async function shipmentTimeline(ndr) {
    if (!ndr) return
    popup('Shipment timeline', '<p id="shipmentLog" role="status">Reading TMS history…</p>')
    const mount = $('#shipmentLog')
    try {
        const history = await api('/tms/timeline/' + encodeURIComponent(ndr))
        if (!mount.isConnected) return
        const epoch = v => typeof v === 'number' ? (v < 1e12 ? v * 1000 : v) : Date.parse(v)
        const entries = history.events.sort((a, b) => epoch(a.at) - epoch(b.at))
        const bad = ['failed', 'timeout', 'error', 'mismatch', 'unverified', 'unavailable', 'not_submitted']
        const labels = { accepted: 'Accepted', verified: 'Verified', success: 'Success', not_started: '', succeeded: 'Verified', unverified: 'Unverified', mismatch: 'Mismatch', failed: 'Failed', error: 'Error', timeout: 'Timeout' }
        mount.outerHTML = `<div id="shipmentLog"><div class="between"><code>${esc(history.awb)}</code><b>${esc(history.status || 'Unavailable')}</b></div>
        ${history.stale ? '<p role="alert">TMS unavailable. Showing saved events.</p>' : ''}
        <small>${entries.length} events · India time · Oldest first</small>
        <ol>${entries.map(e => {
            const t = epoch(e.at), status = labels[e.result] ?? e.result
            const detail = [e.text, e.code ? 'HTTP ' + e.code : '', e.attempt ? 'Attempt ' + e.attempt : ''].filter(Boolean).join(' · ')
            return `<li class="${bad.includes(e.result) ? 'problem' : ''}"><small>${esc(e.source)} · ${Number.isFinite(t) ? esc(stamp(t, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', second: '2-digit' })) : 'Time unavailable'}</small>
            <div class="between"><b>${esc(String(e.title || 'Event').replaceAll('_', ' '))}</b>${status ? `<span class="tag">${esc(status)}</span>` : ''}</div>${detail ? `<p>${esc(detail)}</p>` : ''}</li>`
        }).join('')}</ol></div>`
    } catch (e) { mount.textContent = e.message || 'Unable to load timeline.' }
}

function deskAction(event, text = '', button = null) {
    return deskOpen(chatId, { event, text, button })
}

function feedStatus(x){
    const chat=x.chatStatus||'', tms=x.status||'', write=x.writeLabel||''
    if(/stopped/i.test(chat)||/opted out/i.test(write))return ['Opted out','']
    if(/rto|return/i.test(tms+' '+chat))return ['RTO','RTO']
    if(/payment pending/i.test(chat+' '+write))return ['Payment pending','Pending']
    if(/needs agent|agent|review/i.test(chat))return ['Needs agent','Pending']
    if(/reattempt_scheduled|delivered/i.test(tms)||/rescued/i.test(chat))return ['Rescued','Rescued']
    if(x.state!=='closed' && (/awaiting reattempt/i.test(chat)||/address updated/i.test(write)))return ['Awaiting reattempt','Pending']
    if(x.chat)return ['Contacted','Contacted']
    return x.state==='closed'?['Closed','']:['Pending','Pending']
}
function drawFeed(){
    const term=feedQuery.toLowerCase().trim()
    feedMatches=feedGroups[feedGroup].filter(x=>(!feedReason||feedReason===x.reason)&&
        [x.awb,x.id,x.name,x.brand,x.city,x.reason,x.status].join(' ').toLowerCase().includes(term))
    const size=tab===1?6:10, pages=Math.max(1,Math.ceil(feedMatches.length/size))
    feedPage=Math.min(pages-1,Math.max(0,feedPage))
    const items=feedMatches.slice(feedPage*size,(feedPage+1)*size)
    $('#feedRows').innerHTML=grid(['AWB Number','Customer','D2C Brand & COD','Failure Reason','Attempted','Status','TMS update','Action'],items.map(x=>{
        const closed=x.state==='closed', date=Date.parse(x.time), [label,style]=feedStatus(x)
        const result=closed?(x.status||'Awaiting verification').replaceAll('_',' '):x.writeLabel||'No update yet'
        return [`<code>${esc(x.awb)}</code><small>${esc(x.city)}</small>${x.id?`<button class="mini" data-ndr="${esc(x.id)}" onclick="shipmentTimeline(this.dataset.ndr)">Timeline</button>`:""}`,
            `<b>${esc(x.name||'—')}</b><small>${esc(langs[x.lang]||x.lang)}</small>`,
            `${esc(x.brand)}<small>${x.mode==='COD'?money(Number(x.amount)):''} ${esc(x.mode)}</small>`,
            esc(reasons[x.reason]||x.reason),`${short(date)}<small>${clock(date)} · #${esc(x.attempt)}</small>`,
            `<span class="pill ${style}">${label}</span>`,
            `${esc(result)}<small>NDR ${closed?'closed':'open'}${x.stale?' · verification pending':''}</small>`,
            data.readOnlyTms?'Read only':x.chat?`<button class="mini" data-chat="${esc(x.chat)}" onclick="go(2,this.dataset.chat)">View Chat</button>`:closed||!x.id?'—':`<button class="mini" data-ndr="${esc(x.id)}" onclick="startOutreach(this)">Trigger AI Outreach</button>`]
    })) + `<div class="between bottom"><span>${fmt(feedMatches.length)} records · Page ${feedPage+1} of ${pages}</span><div class="tools"><button class="mini" onclick="feedPage--;drawFeed()" ${feedPage?'':'disabled'}>Previous</button><button class="mini" onclick="feedPage++;drawFeed()" ${feedPage+1>=pages?'disabled':''}>Next</button></div></div>`
}
function exportFeed() {
    downloadCSV([['AWB', 'NDR', 'Brand', 'Reason', 'NDR state', 'Last known status', 'COD', 'City', 'Attempted'],
    ...feedMatches.map(x => [x.awb, x.id || '', x.brand, x.reason, x.state || 'open', x.status || '', x.amount, x.city, x.time])])
}
function editAccess() {
    if (!data.readOnlyTms) return changeAccess({logout:true})
    popup('Unlock sandbox edits', `<form onsubmit="event.preventDefault();changeAccess({code:this.elements.code.value.trim()})">
        <label>Access code<input type="password" name="code" autocomplete="off" required></label>
        <p>Use sample data only. Edits are shared with other visitors.</p>
        <p id="accessError" role="alert"></p><button class="primary">Unlock edits</button></form>`)
}
async function changeAccess(body) {
    try { await api('/sandbox/access',body); location.reload() }
    catch(e) { if ($('#accessError')) $('#accessError').textContent=e.message; else notify(e.message) }
}
async function showFeed(force = false) {
    const token = version
    $('header p').textContent = data.hosted ? 'Shared training TMS. Changes are visible to all visitors. Use sample details only.' : 'Track delivery failures in the TMS sandbox. New shows open NDRs detected in the last 24 hours.'
    tmsDates()
    if (!$('#feedRows')) $('#page').textContent = 'Loading TMS records…'
    try {
        const f = await api('/tms/feed', force ? {} : null)
        if (token !== version || ![1, 3].includes(tab) || !showSandbox) return
        const range = x => !feedDates || (day(Date.parse(x.time)) >= since && day(Date.parse(x.time)) <= until)
        const open = f.rows.filter(range), closed = f.closed.filter(range)
        feedGroups = { Open: open, New: open.filter(x => x.detected > Date.now() - 86400000), Closed: closed, All: [...open, ...closed] }
        const status = f.state === 'Syncing' ? `Syncing · ${fmt(f.count)} scanned` : f.state === 'Failed' ? 'Sync failed · retry scheduled' : f.state
        const last = f.updated ? `Last import ${short(f.updated)} ${clock(f.updated)}` : 'Waiting for first complete import'
        updateSync(f)
        const metrics = tab === 3 ? cards([['Open NDRs', fmt(open.length), 'Current selection'], ['Closed NDRs', fmt(closed.length), 'Current selection'], ['TMS sync', esc(f.state), last]]) : ''
        const changes = f.changes || {}
        const access = data.editorEnabled ? `<button class="mini" onclick="editAccess()">${data.readOnlyTms?'Unlock edits':'Lock edits'}</button>` : ''
        $('#page').innerHTML = metrics + `<div class="between bar"><div class="tabs">${Object.entries(feedGroups).map(([label, items]) => `<button class="${label === feedGroup ? 'on' : ''}" onclick="feedGroup='${label}';feedPage=0;render()">${label} (${fmt(items.length)})</button>`).join('')}</div>${access}
        <div class="tools"><button onclick="showSandbox=false;render()">Demo data</button><button onclick="exportFeed()">${icon(11)}Export CSV</button><button class="primary" onclick="this.disabled=true;showFeed(true)" ${f.state === 'Syncing' ? 'disabled' : ''}>${icon(14)}Sync TMS</button></div></div>
        <article class="list"><div class="between controls"><div class="tools"><label class="search">${icon(13)}<input type="search" placeholder="Search AWB, customer, brand or city" aria-label="Search sandbox" value="${esc(feedQuery)}" oninput="feedQuery=this.value;feedPage=0;drawFeed()"></label>
        <select aria-label="Failure reason" onchange="feedReason=this.value;feedPage=0;drawFeed()"><option value="">All Failure Reasons</option>${Object.entries(reasons).map(([k, v]) => `<option value="${k}" ${feedReason === k ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
        <small role="status">${esc(status)} · ${last}<br>Last scan · ${changes.new || 0} new · ${changes.changed || 0} changed · ${changes.removed || 0} removed${f.pending ? ` · ${f.pending} pending verification` : ''}</small></div><div id="feedRows"></div></article>`
        drawFeed()
    } catch {
        if (token !== version) return
        $('header .pill').textContent = 'TMS · Offline'
        $('#page').innerHTML = '<article class="pad">Could not load TMS records. <button onclick="render()">Retry</button></article>'
    }
}
async function render(fresh = null) {
    const current = ++version
    rows = data.rows.filter(x => day(x.time) >= since && day(x.time) <= until).sort((a, b) => b.updated - a.updated)
    $('nav').innerHTML = titles.map((t, i) => `<button title="${t}" onclick="go(${i})" class="${tab === i ? 'on' : ''}">${icon(i)}<span>${t}</span>${i === 2 ? `<em>${data.tmsFeed && showSandbox ? data.tmsChatCount || 0 : rows.filter(x => active(x) && (!data.reference || x.updated > Date.now() - 90 * 60000)).length}</em>` : ''}</button>`).join('')
    $('header').innerHTML = `<div><h1>${titles[tab]}</h1><p>${desc[tab]}</p></div><div class="tools"><span class="pill Rescued">${data.live ? 'TMS · ' + esc(data.connection) : data.hosted ? 'Demo · Sample data' : 'Demo · Local data'}</span><button onclick="dates()">${icon(9)} ${short(since)} – ${short(until)}, ${until.slice(0, 4)}</button><button class="bell" aria-label="Notifications" onclick="alerts()">${icon(10)}${rows.some(x => x.error || x.status === 'Needs agent') ? '<i></i>' : ''}</button><button class="avatar" onclick="go(6)" aria-label="Settings">RK</button></div>`
    if (tmsView()) {
        updateSync(data.tmsFeed)
        if (tab >= 6) $('header .tools button').hidden = true
        if ([0, 4, 5].includes(tab)) {
            tmsDates()
            $('header p').textContent = ['TMS sandbox · Confirmed shipment outcomes and customer contact.', 'TMS sandbox · Protected COD value and estimated freight savings.', 'TMS sandbox · Conversation workload and verification status.'][[0, 4, 5].indexOf(tab)]
            if (!fresh) $('#page').textContent = 'Loading TMS metrics…'
            try {
                const m = fresh || await getOps()
                if (current !== version) return
                $('#page').innerHTML = operationsPage(m)
                indicators(m)
            } catch {
                if (current !== version) return
                updateSync(null)
                $('#page').textContent = 'TMS metrics unavailable. Retrying automatically.'
            }
            return
        }
        if (ops) indicators(ops)
        if (tab === 2 || tab === 6 || tab >= 7) {
            getOps().then(m => { if (tmsView() && current === version) indicators(m) }).catch(() => { if (tmsView()) updateSync(null) })
        }
    }
    if (tab >= 7 && window.rescueLab) return window.rescueLab(tab)
    if ([1, 3].includes(tab) && data.tmsFeed && showSandbox) return showFeed()
    if (deskMode()) return deskInbox()
    if (tab === 2) return chats()
    $('#page').innerHTML = tab === 1 || tab === 3 ? listing() : tab === 6 ? settings() : analysisPage()
    if (tab === 1 || tab === 3) table()
    if (data.tmsFeed && (tab === 1 || tab === 3)) $('#page').insertAdjacentHTML('afterbegin', '<div class="between bar"><small>Simulated shipments</small><button onclick="showSandbox=true;go(tab)">View TMS shipments</button></div>')
}
function cards(list) { return `<div class="cards">${list.map(([label, n, details]) => `<article><small>${label}</small><strong>${n}</strong><p>${details}</p></article>`).join('')}</div>` }
function search(placeholder) { return `<label class="search">${icon(13)}<input type="search" value="${esc(q)}" placeholder="${placeholder}" oninput="q=this.value;page=chatPage=0;tab===2?inbox():table()"></label>` }
function listing() {
    const ndr = tab === 1, opts = ndr ? Object.entries(reasons) : [...new Set(rows.map(x => x.carrier))].map(x => [x, x])
    return (ndr ? `<div class="between bar"><div class="tabs">${['All', 'Rescued', 'Pending', 'Contacted', 'RTO'].map(s => `<button class="${s === statusFilter ? 'on' : ''}" onclick="statusFilter='${s}';page=0;selected.clear();render()">${s} (${fmt(rows.filter(x => s === 'All' || state(x) === s).length)})</button>`).join('')}</div><div class="tools"><button onclick="downloadCSV()">${icon(11)}Export CSV</button><button class="primary" onclick="outreach()">${icon(12)}Trigger AI Outreach</button></div></div>` :
        cards([['Active COD Shipments', fmt(rows.filter(x => x.mode === 'COD' && active(x)).length), `Across ${new Set(rows.map(x => x.brand)).size} D2C brands`], ['Re-attempts Scheduled', fmt(rows.filter(x => x.outcome === 'reattempt').length), 'Recorded delivery slots'], ['TMS Sync', data.live ? data.connection : 'Demo', `${rows.filter(x => x.error).length} failed updates`]])) +
        `<article class="list"><div class="between controls"><div class="tools">${search(ndr ? 'Search AWB, customer, or brand…' : 'Search AWB, city, or courier…')}<select aria-label="Filter rows" onchange="filter=this.value;page=0;table()"><option value="">${ndr ? 'All Failure Reasons' : 'All Couriers'}</option>${opts.map(([k, v]) => `<option value="${esc(k)}" ${filter === k ? 'selected' : ''}>${esc(v)}</option>`).join('')}</select></div>${ndr ? `<small id="selection">${data.live ? 'TMS polling enabled' : 'Simulated courier data'}</small>` : `<button onclick="sync()">${icon(14)}${data.live ? 'Force TMS Sync' : 'Refresh data'}</button>`}</div><div id="table"></div></article>`
}
const matches = () => rows.filter(x => (statusFilter === 'All' || state(x) === statusFilter) && (!filter || filter === (tab === 1 ? x.reason : x.carrier)) && find(x))
const find = x => [x.awb, x.name, x.brand, x.city, x.id, x.carrier].join(' ').toLowerCase().includes(q.trim().toLowerCase())
function check(id, on) { if (on) selected.add(id); else selected.delete(id) }
function togglePage(on) { matches().slice(page * 6, page * 6 + 6).forEach(x => check(x.id, on)); table() }
function table() {
    const a = matches(), start = page * 6, items = a.slice(start, start + 6), ndr = tab === 1
    if (ndr) $('#selection').textContent = selected.size ? selected.size + ' selected' : data.live ? 'TMS polling enabled' : 'Simulated courier data'
    const labels = ndr ? [`<input aria-label="Select page" type="checkbox" ${items.length && items.every(x => selected.has(x.id)) ? 'checked' : ''} onchange="togglePage(this.checked)">`, 'AWB Number', 'Customer Name', 'D2C Brand & COD', 'Failure Reason', 'AI Conversation', 'Status', 'Action'] : ['AWB Number', 'Courier Partner', 'D2C Brand', 'Destination', 'COD Value', 'Transit Stage', 'Last Update']
    $('#table').innerHTML = grid(labels, items.map(x => {
        let id = esc(x.id), awb = `<code>${id}</code>`, btn = `data-id="${id}" onclick="go(2,this.dataset.id)"`
        return ndr ? [`<input type="checkbox" data-id="${id}" aria-label="Select ${id}" ${selected.has(x.id) ? 'checked' : ''} onchange="check(this.dataset.id,this.checked);table()">`, `${awb}<small>${esc(x.carrier)}</small>`, `<b>${esc(x.name)}</b><p>+91 ${esc(x.phone)} · ${esc(x.lang.toUpperCase())}</p>`, `${esc(x.brand)}<small>${money(x.amount)} ${esc(x.mode)}</small>`, reasons[x.reason], `${info(x)}<small>${age(x.updated)} ago</small>`, badge(x), `<button class="mini" ${btn}>View Chat</button>`] :
            [`<button class="plain" ${btn}>${awb}</button>`, esc(x.carrier), esc(x.brand), `${esc(x.city)} (${esc(x.pin)})`, money(x.amount), badge(x, info(x)), age(x.updated) + ' ago']
    }), ndr ? 'ndr' : 'ships') + `<div class="between bottom"><span>Showing ${items.length ? start + 1 : 0}–${start + items.length} of ${fmt(a.length)} ${ndr ? 'NDR ' : ''}shipments</span><div class="tools"><button class="mini" ${page ? '' : 'disabled'} onclick="page--;table()">Previous</button><button class="mini" ${start + 6 < a.length ? '' : 'disabled'} onclick="page++;table()">Next</button></div></div>`
}
function grid(labels, items, cls = '') { return `<div class="scroll"><table class="${cls}"><thead><tr>${labels.map(t => `<th>${t}</th>`).join('')}</tr></thead><tbody>${items.map(r => `<tr>${r.map(t => `<td>${t}</td>`).join('')}</tr>`).join('')}</tbody></table></div>${items.length ? '' : '<p class="pad">No matching records</p>'}` }
async function sync() { try { await api('/sync', {}); await load(); notify(data.live ? 'TMS polling requested' : 'Data refreshed') } catch (e) { notify(e.message) } }
async function outreach() {
    let list = rows.filter(x => selected.has(x.id) && x.eligible)
    if (!list.length) return notify('Select queued shipments or unanswered chats older than 30 minutes.')
    if (!confirm('Simulate outreach for ' + list.length + ' eligible shipments?')) return
    let count = 0
    for (let x of list) try { await api('/api/' + x.id, { type: 'outreach' }); count++ } catch { }
    selected.clear(); await load(); notify(count + ' chats updated')
}

const groups = [() => true, x => ['Waiting', 'Awaiting reattempt'].includes(x.status), x => ['Needs agent', 'Agent', 'Review'].includes(x.status)]
async function chats() {
    $('#page').innerHTML = `<article class="chat"><section class="inbox"><div class="pad">${search('Search customer or AWB')}<div class="groups">${['All', 'AI Active', 'Escalated'].map((s, i) => `<button class="${i === chatFilter ? 'primary' : ''}" onclick="chatFilter=${i};chatId='';chatPage=0;chats()">${s} (${rows.filter(groups[i]).length})</button>`).join('')}</div></div><div id="inbox"></div></section><section id="conversation"></section><section id="context"></section></article>`
    if (data.tmsFeed) $('.inbox .pad').insertAdjacentHTML('beforeend', '<button class="mini" onclick="showSandbox=!showSandbox;go(2)">' + (showSandbox ? 'Demo chats' : 'TMS chats') + '</button>')
    let a = rows.filter(groups[chatFilter]).filter(find)
    if (!a.some(x => x.id === chatId)) chatId = (a.find(active) || a[0])?.id
    inbox()
    if (chatId) return openChat(chatId)
    $('#conversation').innerHTML = '<p class="pad">No matching chats</p>'
}
function inbox() {
    const a = rows.filter(groups[chatFilter]).filter(find)
    const pos = a.findIndex(x => x.id === chatId)
    if (pos > 0) a.unshift(...a.splice(pos, 1))
    $('#inbox').innerHTML = a.slice(0, 30 + chatPage * 30).map(x => `<button class="contact ${x.id === chatId ? 'on' : ''}" data-id="${esc(x.id)}" onclick="openChat(this.dataset.id)"><div class="between"><b>${esc(x.name)}</b><small>${age(x.updated)}</small></div><div class="between"><code>${esc(x.awb || x.id)} · ${esc(x.lang.toUpperCase())}</code><i class="${state(x)}"></i></div><p>${esc(x.preview)}</p></button>`).join('') + (a.length > 30 + chatPage * 30 ? '<button onclick="chatPage++;inbox()">Show more</button>' : a.length ? '' : '<p class="pad">No matching chats</p>')
}
async function openChat(id, body) {
    if (deskMode()) return deskOpen(id)
    const token = ++version
    try {
        const c = await api('/api/' + encodeURIComponent(id), body)
        if (token !== version) return

        const x = rows.find(r => r.id === id)
        if (!x) return
        if (body) {
            Object.assign(x, {
                status: c.status, lang: c.lang, pending: c.pending?.action, outcome: c.outcome,
                updated: c.updated, preview: c.messages.at(-1)?.text, error: c.error
            })
            rows.sort((a, b) => b.updated - a.updated)
        }
        chatId = id; inbox()
        let agent = c.status === 'Agent', p = c.pending || c.result, action = p?.action || c.outcome
        let pref = action === 'reattempt' && p ? p.body.date + ' · ' + p.body.slot : action === 'address_update' && p ? Object.values(p.body).join(', ') : outcomes[action] || 'No preference yet'
        $('#conversation').innerHTML = `<div class="person"><div class="tools"><span class="avatar">${esc(x.name.split(' ').map(s => s[0]).join('').slice(0, 2))}</span><div><b>${esc(x.name)}</b> ${badge(x)}<p>+91 ${esc(x.phone)} · ${langs[x.lang]} · Simulated chat</p></div></div>${active(x) ? `<button onclick="act('${agent ? 'release' : 'take'}')">${agent ? 'Resume automation' : 'Take Over from AI'}</button>` : ''}</div>
 <div class="thread"><small class="event">${short(x.time)} · ${clock(x.time)} · NDR Triggered (${reasons[x.reason]})</small>${c.messages.map(m => `<div class="bubble ${m.from}"><div class="between"><b>${m.from === 'Customer' ? esc(x.name) : m.from === 'Relay' ? (m.source === 'OpenRouter' ? 'Dellivery AI · OpenRouter' : 'Dellivery Assistant') : 'Operations Agent'}</b><small>${clock(m.time)}</small></div>${esc(m.text)}</div>`).join('')}</div>
 ${active(x) ? `<form class="composer" onsubmit="event.preventDefault();act($('#role').value,$('#msg').value)"><div class="tools"><button type="button" class="mini" onclick="act('propose','reattempt')">Request Slot</button>${data.config.upi && x.mode === 'COD' ? `<button type="button" class="mini" onclick="act('propose','prepaid')">Offer UPI Link</button>` : ''}<button type="button" class="mini" onclick="landmark()">Verify Landmark</button></div>
 <div class="tools"><select id="role" aria-label="Message sender"><option value="customer">Customer</option>${agent ? '<option value="agent" selected>Agent</option>' : ''}</select><input id="msg" required maxlength="600" placeholder="${agent ? 'Type a message…' : 'Simulate customer reply…'}"><button class="primary">Send ${icon(15)}</button></div></form>` : ''}`
        $('#context').innerHTML = `<h2>Shipment Context</h2><code>${esc(id)}</code><hr>${[['D2C Brand', x.brand], ['COD Amount', money(x.amount)], ['Courier', x.carrier], ['Failure Reason', reasons[x.reason]], ['Attempts', x.attempt]].map(([k, v]) => `<div class="pair"><p>${k}</p><span>${esc(v)}</span></div>`).join('')}
 <div class="pref"><small>AI Extracted Preference</small>${esc(pref)}<small>${esc(x.city)} · ${esc(x.pin)}</small></div>
 ${c.suggestion ? '<p>Suggested intent · ' + esc(c.suggestion) + '</p>' : ''}<div class="actions"><hr>${c.error ? `<p>${esc(c.error)}</p><button onclick="act('retry')">Retry Sync</button>` : ''}${active(x) ? `<button class="primary" onclick="slotHelp()">${icon(14)} ${c.pending ? 'Review & Confirm' : 'Schedule Re-attempt'}</button><button onclick="act('propose','rto')">Request RTO Confirmation</button>` : `<p>${info(x)}</p>`}</div>`
        $('.thread').scrollTop = 999999
    } catch (e) { notify(e.message) }
}
let sending = false
async function act(type, text) {
    if (sending) return
    const thread = $('.thread')
    const customer = type === 'customer' && text?.trim()
    const form = $('.composer')
    sending = true
    if (form) for (const el of form.elements) el.disabled = true
    let preview
    if (customer && thread) {
        preview = document.createElement('div')
        preview.innerHTML = '<div class="bubble Customer">' + esc(text) + '</div><small role="status">Sending…</small>'
        thread.append(preview)
        if (!/^stop\b/i.test(text) && !$('#role')?.querySelector('[value=agent]')) {
            preview.lastElementChild.textContent = 'Preparing reply…'
        }
        thread.scrollTop = thread.scrollHeight
    }
    try { await openChat(chatId, { type, text }) }
    finally {
        sending = false
        preview?.remove()
        if (form) for (const el of form.elements) el.disabled = false
    }
}
async function landmark() { try { await api('/api/' + chatId, { type: 'take' }); await act('agent', 'Please confirm your house number, street, nearby landmark and six-digit pincode.') } catch (e) { notify(e.message) } }
function slotHelp() {
    const x = rows.find(r => r.id === chatId)
    if (x.pending) return popup('Customer confirmation', `<p>Review the request in chat. Simulating customer approval will ${data.live ? 'submit this change to the sandbox' : 'record this change in the demo'}.</p><button class="primary" onclick="closePop();act('customer','Yes')">Simulate customer confirmation</button>`)
    popup('Request delivery slot', `<p>Simulate the customer selecting a date and time in IST. Confirmation is required.</p><select id="slotDay">${data.slots.map(d => `<option>${d}</option>`).join('')}</select><select id="slotTime"><option>morning</option><option>afternoon</option><option>evening</option></select><button class="primary" onclick="chooseSlot()">Request slot</button>`)
}
async function chooseSlot() {
    const value = $('#slotDay').value + ' ' + $('#slotTime').value
    closePop()
    if (rows.find(x => x.id === chatId).status === 'Agent') await api('/api/' + chatId, { type: 'release' })
    await act('customer', value)
}
function settings() {
    let c = data.config
    return `<div class="settings"><article><h2>TMS & Courier Integrations</h2><p>Shipment ingestion and delivery updates</p><hr><div class="integrations">${[data.tmsFeed ? ['Dellivery TMS', 'Sandbox · Shipments', data.tmsFeed.state] : ['Dellivery TMS', data.live ? 'NDR polling' : 'Local SQLite', data.connection], ['WhatsApp Business', 'Customer conversations', ops?.whatsapp ? 'Configured' : window.waLabel || 'Disconnected'], ['Address validation', data.tmsFeed || data.live ? 'Pincode API' : 'Pilot pincodes', data.tmsFeed || data.live ? 'Sandbox' : 'Demo'], [data.agent ? 'Free AI assistance' : 'Language rules', 'English, Hindi, Telugu, Hinglish, Tamil', 'Active']].map(([a, b, s]) => `<div class="between"><div><b>${a}</b><p>${b}</p></div><span class="tag" ${a === 'Dellivery TMS' ? 'id="syncSetting"' : ''}>${esc(s)}</span></div>`).join('')}</div></article>
 <article><h2>WhatsApp Business & AI Rules</h2><p>Configure automated outreach timing and payment options</p><hr><form onsubmit="event.preventDefault();saveSettings()"><div class="fields"><label>Official WABA Number<input id="number" type="tel" placeholder="Demo number only · display only" maxlength="22" value="${esc(c.number)}"></label><label>Outreach Delay After New NDR<select id="delay">${[0, 5, 10, 15, 20, 25].map(n => `<option value="${n}" ${c.delay === n ? 'selected' : ''}>${n} minutes</option>`).join('')}</select></label></div>
 <label class="between"><div><b>Offer COD to UPI conversion</b><p>Ask the customer to confirm before requesting a payment link</p></div><input id="upi" type="checkbox" ${c.upi ? 'checked' : ''}></label><hr><button class="primary">Save Configuration</button></form></article></div>`
}
async function saveSettings() { try { data.config = await api('/config', { number: $('#number').value, delay: +$('#delay').value, upi: $('#upi').checked }); notify('Configuration saved') } catch (e) { notify(e.message) } }
const saved = a => a.filter(x => x.status === 'Rescued'), value = a => saved(a).reduce((v, x) => v + (x.mode === 'COD' ? x.amount : 0), 0)
const region = x => ['Mumbai', 'Pune'].includes(x.city) ? 'West' : ['Chennai', 'Coimbatore', 'Hyderabad', 'Bengaluru'].includes(x.city) ? 'South' : x.city === 'Patna' ? 'East' : ['Jaipur', 'Lucknow', 'Delhi'].includes(x.city) ? 'North' : 'Other'
function analysisPage() {
    const n = rows.length, r = saved(rows), total = value(rows), done = rows.filter(x => ['Rescued', 'Returned'].includes(x.status))
    const avg = done.length ? Math.round(done.reduce((v, x) => v + x.updated - x.time, 0) / 60000 / done.length) + 'm' : '—'
    const perf = tab === 5, overview = tab === 0
    const stats = overview ? [['Total NDRs', fmt(n), 'Failed delivery attempts'], ['Rescued', fmt(r.length), pct(r.length, n) + ' rescue rate'], ['Needs Agent', fmt(rows.filter(x => x.status === 'Needs agent').length), 'Awaiting takeover']] : perf ? [['AI Active', fmt(rows.filter(groups[1]).length), 'Waiting for a reply'], ['Escalated', fmt(rows.filter(groups[2]).length), 'Includes agent takeovers'], ['Cost per Rescue', r.length ? '₹' + (rows.reduce((v, x) => v + x.count * .5, 0) / r.length).toFixed(2) : '—', 'Assumes ₹0.50 per outgoing message']] : [['COD Value Protected', money(total), 'Recorded fixes · delivery unverified'], ['Estimated RTO Cost Avoided', money(r.length * 185), 'Assumes ₹185 per avoided return'], ['Avg. Time to Resolution', avg, 'Includes rescues and returns']]
    let groupsBy = Object.entries(Object.groupBy(rows, x => perf ? langs[x.lang] : overview ? reasons[x.reason] : x.brand)).map(([k, a]) => [k, a.length, saved(a).length, pct(saved(a).length, a.length), value(a)]).sort((a, b) => b[2] - a[2])
    let labels = [perf ? 'Language' : overview ? 'Failure Reason' : 'D2C Brand', 'NDR Events', 'Rescued', 'Rescue Rate', 'COD Saved']
    report = [labels, ...groupsBy]
    return `<div class="between bar"><p>Aggregated across ${new Set(rows.map(x => x.brand)).size} D2C brands</p><div class="tools">${overview ? '<button onclick="go(1)">View NDRs</button>' : tab === 4 ? `<button onclick="schedule()">${icon(15)}Schedule Report</button>` : ''}<button class="primary" onclick="downloadCSV()">${icon(11)}Export Report</button></div></div>${cards(stats)}
 <div class="reports"><article><div class="pad"><h2>${perf ? 'Recovery by Language' : overview ? 'Recovery by Failure Reason' : 'Top D2C Brands by Recovery Volume'}</h2><p>Rescue rate and COD value protected this period</p></div>${grid(labels, groupsBy.map(([k, n, r, p, v]) => [`<b>${esc(k)}</b>`, n, r, `<span class="green">${p}</span>`, money(v)]))}</article><article class="regions"><h2>Rescue Rate by Region</h2><p>Zone-wise recovery performance</p>${Object.entries(Object.groupBy(rows, region)).map(([k, a]) => [k, saved(a).length / a.length]).sort((a, b) => b[1] - a[1]).map(([k, v], i) => `<div class="region"><div class="between">${k}<span>${pct(v, 1)}</span></div><div class="track"><div style="width:${100 * v}%;background:${['#10b981', '#10b981', '#3b82f6', '#f59e0b'][i] || '#64748b'}"></div></div></div>`).join('')}</article></div>`
}
function downloadCSV(src) {
    let arr = src || (tab === 1 ? [['AWB', 'Brand', 'Reason', 'Status', 'COD', 'City'], ...matches().filter(x => !selected.size || selected.has(x.id)).map(x => [x.id, x.brand, x.reason, state(x), x.amount, x.city])] : report)
    const csv = arr.map(row => row.map(v => '"' + String(v).replace(/^[=+@-]/, "'").replaceAll('"', '""') + '"').join(',')).join('\r\n')
    let a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff', csv])); a.download = 'Dellivery-' + until + '.csv'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}
function schedule() {
    if (tmsView()) return tmsSchedule();
    popup('Schedule local report', `<p>Save a daily brand summary for the last 30 days in this browser while the dashboard is open. No email is sent.</p><button onclick="localStorage.daily=1;localStorage.last='';daily();closePop();schedule()">Enable daily snapshot</button>${localStorage.daily ? `<button onclick="delete localStorage.daily;closePop();schedule()">Disable</button>` : ''}${localStorage.last ? `<button onclick="downloadCSV(JSON.parse(localStorage.snapshot))">Download ${localStorage.last}</button>` : ''}`)
}
function tmsSchedule() {
    popup('Daily TMS report', `<p>Save the latest all-dates TMS summary in this browser once per day while the dashboard is open.</p><button onclick="localStorage.tmsDaily=1;localStorage.tmsLast='';daily();closePop();tmsSchedule()">Enable daily snapshot</button>${localStorage.tmsDaily ? '<button onclick="delete localStorage.tmsDaily;closePop();tmsSchedule()">Disable</button>' : ''}${localStorage.tmsLast ? '<button onclick="downloadCSV(JSON.parse(localStorage.tmsSnapshot))">Download ' + esc(localStorage.tmsLast) + '</button>' : ''}`)
}
function daily() {
    if (tmsView()) {
        const date = day(Date.now())
        if (localStorage.tmsDaily && localStorage.tmsLast !== date) api('/tms/metrics').then(m => {
            if (!m.sync.updated) return
            localStorage.tmsSnapshot = JSON.stringify([['TMS sandbox', date], ...Object.entries(m.totals)])
            localStorage.tmsLast = date
        }).catch(() => { })
        return
    }
    let today = day(Date.now())
    if (data && localStorage.daily && localStorage.last !== today) {
        let a = data.rows.filter(x => Date.now() - x.time < 30 * 86400000)
        localStorage.snapshot = JSON.stringify([['Brand', 'NDRs', 'Rescued', 'COD saved'], ...Object.entries(Object.groupBy(a, x => x.brand)).map(([k, b]) => [k, b.length, saved(b).length, value(b)])])
        localStorage.last = today
    }
}
$('.collapse').innerHTML = icon(7)
$('#support').innerHTML = icon(8) + '<span>Help & Support</span>'
load()
setInterval(async () => {
    try {
        daily()
        if (tmsView()) {
            if (document.hidden || refreshing || sending) return
            refreshing = true
            const token = version
            try {
                const m = await getOps()
                if (token !== version || !tmsView() || sending) return
                indicators(m)
                if (tab >= 6 || $('dialog').open || document.activeElement.matches('input, select') || $('#msg')?.value || document.querySelector('#context details[open]')) return
                await render(m)
            } catch { if (token === version) updateSync(null) }
            finally { refreshing = false }
            return
        }
        if (sending || tab >= 6 || $('dialog').open || document.hidden || document.activeElement.matches('input, select') || $('#msg')?.value) return
        const token = version, next = await api('/api')
        if (sending || token !== version || $('#msg')?.value || $('dialog').open || document.activeElement.matches('input, select')) return
        if (tab === 2 && chatId && !deskMode()) {
            const before = data.rows.find(x => x.id === chatId)
            const after = next.rows.find(x => x.id === chatId)
            if (before && after && before.updated === after.updated && before.status === after.status && before.error === after.error) {
                data = next
                rows = next.rows.filter(x => day(x.time) >= since && day(x.time) <= until).sort((a, b) => b.updated - a.updated)
                const offset = $('#inbox').scrollTop
                inbox()
                $('#inbox').scrollTop = offset
                return
            }
        }
        data = next; await render()
    } catch (e) { notify(e.message) }
}, 15000)
