"use strict";
;
(() => {
    const el = (id) => document.getElementById(id);
    const val = (id) => el(id).value;
    const on = (id, fn) => { if (el(id))
        el(id).onclick = () => Promise.resolve(fn()).catch(error => notify(error.message)); };
    const label = (x) => esc(x.replaceAll('_', ' '));
    const opt = (id, t) => `<option value="${esc(id)}">${esc(t)}</option>`;
    const btn = (id, t, primary = false) => `<button type="button" id="${id}" class="${primary ? 'primary' : ''}">${t}</button>`;
    async function request(path, body) {
        const r = await fetch('/lab/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
        const j = await r.json();
        if (!r.ok)
            throw Error(j.detail || j.error || 'Request failed');
        return j;
    }
    let conf, state, sample = -1, playing = false, busy = false, report, mode = 'offline';
    const bubbles = (messages) => messages.map(m => `<div class="bubble ${m.role === 'customer' ? 'Customer' : ''}"><div class="between"><b>${esc(m.role)}</b><small>${new Date(m.at * 1000).toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit' })}</small></div>${esc(m.text)}</div>`).join('');
    function show() {
        if (!state || !el('chatlog'))
            return;
        const s = state;
        el('chatlog').innerHTML = bubbles(s.messages);
        el('chatlog').scrollTop = el('chatlog').scrollHeight;
        el('ops').innerHTML = ['reason', 'language', 'intent', 'workflow', 'step', 'fields', 'missing', 'pending', 'confirmed', 'tms_status', 'outcome', 'reminders', 'takeover', 'tokens', 'cost', 'ai_attempts', 'ai_valid', 'delivery'].map(k => `<div><small>${label(k === 'pending' ? 'proposed action' : k === 'cost' ? 'provider cost USD' : k)}</small><code>${esc(typeof s[k] === 'object' ? JSON.stringify(s[k] ?? '—') : s[k])}</code></div>`).join('');
        const closed = ['closed', 'done', 'stopped'].includes(s.step), live = s.channel === 'wa';
        el('actionsLab').innerHTML = sample >= 0 ? '' : closed ? '' : `<div class="tools">${!live && !s.takeover ? s.options.map((o, i) => btn('op' + i, esc(o.label))).join('') : ''}${btn('manual', s.takeover ? 'Resume automation' : 'Human takeover')}${!live && s.due ? btn('advance', 'Advance clock') : ''}</div>`;
        const input = el('sayLab');
        input.disabled = closed || sample >= 0 || (live && !s.takeover);
        input.placeholder = s.takeover ? 'Operator reply' : 'Customer message';
        el('sendLab').disabled = input.disabled;
        s.options.forEach((o, i) => on('op' + i, () => turn('message', '', o.id)));
        on('manual', () => turn(s.takeover ? 'release' : 'take'));
        on('advance', () => turn('tick'));
    }
    async function turn(event, text = '', button) {
        if (!state || busy)
            return;
        busy = true;
        el('typing').textContent = 'Preparing reply…';
        try {
            state = await request('session/' + state.id, { event, text, button });
            if (tab === 7) {
                show();
                el('sayLab').value = '';
            }
        }
        finally {
            busy = false;
            if (el('typing'))
                el('typing').textContent = '';
        }
    }
    function fill(index) {
        const x = rows[index];
        if (!x)
            return;
        const set = (id, value) => el(id).value = value;
        set('brandLab', x.brand);
        set('personLab', x.name);
        set('amountLab', String(x.amount));
        set('reasonLab', x.reason);
        set('languageLab', conf.languages.includes(x.lang) ? x.lang : 'en');
    }
    async function start(idx = -1) {
        if (busy)
            return;
        playing = false;
        sample = idx;
        const ship = rows[+val('shipLab')];
        state = await request('start', { sample: idx < 0 ? null : idx, awb: ship?.id, city: ship?.city || 'Bengaluru', customer_name: val('personLab'), language: val('languageLab'), brand: val('brandLab'), cod_amount: val('amountLab'), reason_code: val('reasonLab'), ai: el('aiLab').checked });
        el('comparison').textContent = '';
        el('sessionTitle').textContent = idx < 0 ? 'Customer simulation' : conf.samples[idx].conversation_id + ' · ' + conf.samples[idx].brand + ' · ' + langs[conf.samples[idx].language] + ' · ' + reasons[conf.samples[idx].reason_code];
        show();
    }
    async function simulator() {
        el('page').innerHTML = `<div class="between bar"><p>Simulation only · ${esc(conf.storage)} · ${conf.redis ? 'Redis online' : 'Local scheduler'}</p><span class="tag">WhatsApp ${window.waLabel}</span></div>
 <article class="labgrid"><section class="labsetup"><h2>Shipment</h2>
 <select id="shipLab" aria-label="Shipment">${rows.map((r, i) => opt(String(i), r.id + ' · ' + r.name)).join('')}</select>
 <label>Failure reason<select id="reasonLab">${conf.reasons.map(k => opt(k, reasons[k])).join('')}</select></label>
 <label>Language<select id="languageLab">${conf.languages.map(k => opt(k, langs[k])).join('')}</select></label>
 <label>Brand<input id="brandLab"></label><label>Customer name<input id="personLab"></label><label>COD amount<input type="number" id="amountLab" min="0"></label>
 <label class="tools"><input id="aiLab" type="checkbox" ${conf.ai ? 'checked' : 'disabled'}> OpenRouter assistance</label>
 ${btn('startLab', 'Start conversation', true)}${btn('resetLab', 'Reset simulation')}<hr>
 <h2>Sample replay</h2><select aria-label="Sample" id="sampleLab">${conf.samples.map((x, i) => opt(String(i), x.conversation_id + ' · ' + x.language + ' · ' + x.brand)).join('')}</select>
 ${btn('loadLab', 'Load Sample Conversation')}<div class="tools">${btn('nextLab', 'Next message')}${btn('playLab', 'Replay full')}${btn('pauseLab', 'Pause')}${btn('compareLab', 'Compare')}</div>
 <pre id="comparison"></pre></section>
 <section class="labchat"><div class="person"><h2 id="sessionTitle">Customer simulation</h2><small>IST · Test actions only</small></div><div id="chatlog" aria-live="polite"></div><small id="typing" role="status"></small><div id="actionsLab"></div>
 <form class="tools" id="labForm"><input id="sayLab" maxlength="900" required><button class="primary" id="sendLab">Send</button></form></section>
 <section class="labstate"><h2>Agent state</h2><div id="ops"></div></section></article><article class="pad" id="waPanel"></article>`;
        fill(0);
        el('shipLab').onchange = () => fill(+val('shipLab'));
        on('startLab', () => start());
        on('resetLab', () => start(sample));
        on('loadLab', () => start(+val('sampleLab')));
        on('nextLab', async () => { if (sample < 0)
            await start(+val('sampleLab')); await turn('next'); });
        on('playLab', async () => {
            if (playing || busy)
                return;
            if (sample !== +val('sampleLab') || !state || !state.due && state.messages.length > 1 && !state.pending)
                await start(+val('sampleLab'));
            playing = true;
            try {
                for (let i = 0; i < (conf.samples[sample].customer_turns.length || 2) && playing && tab === 7; i++) {
                    await turn('next');
                    await new Promise(ok => setTimeout(ok, 750));
                }
            }
            finally {
                playing = false;
            }
        });
        on('pauseLab', () => { playing = false; });
        on('compareLab', async () => { if (sample < 0 || !state)
            return notify('Load a sample first'); const r = await request('compare/' + state.id); el('comparison').textContent = JSON.stringify({ predicted: r.predicted, expected: r.expected, passed: r.passed }, null, 2); });
        el('labForm').onsubmit = e => { e.preventDefault(); void turn(state?.takeover ? 'operator' : 'message', val('sayLab')).catch(err => notify(err.message)); };
        await start();
        const agents = await request('operators');
        if (!el('waPanel'))
            return;
        el('waPanel').innerHTML = '<h2>WhatsApp operations</h2><p>Only consented shipments appear here. Operator replies go to WhatsApp after takeover.</p>' + agents.map((v, i) => btn('wa' + i, esc(v.label))).join('');
        agents.forEach((v, i) => on('wa' + i, async () => { playing = false; sample = -1; state = await request('session/' + v.id); el('sessionTitle').textContent = 'WhatsApp · ' + v.label; show(); }));
    }
    function results() {
        if (!report)
            return;
        const r = report;
        const group = (title, g) => `<article><h2>${title}</h2><table><thead><tr><th>Group</th><th>N</th><th>Action %</th><th>Exact %</th></tr></thead><tbody>${Object.entries(g).map(([k, v]) => `<tr><td>${label(k)}</td><td>${v.total}</td><td>${v.action}</td><td>${v.exact}</td></tr>`).join('')}</tbody></table></article>`;
        const cols = [...new Set(Object.values(r.matrix).flatMap(Object.keys))];
        el('scores').innerHTML = `<div class="between bar"><h2>${esc(r.mode)} · 21 Dec 2026 IST</h2><div class="tools"><a href="/lab/download/${mode}/json">Download JSON</a><a href="/lab/download/${mode}/csv">Download CSV</a></div></div>
 <div class="scoregrid">${Object.entries(r.metrics).map(([k, v]) => `<article><small>${label(k)}</small><strong>${v ?? '—'}</strong></article>`).join('')}</div>
 <div class="breakdowns">${group('Language', r.by_language)}${group('Failure reason', r.by_reason)}${group('Outcome', r.by_outcome)}</div>
 <article class="scroll"><h2>Confusion matrix</h2><table><thead><tr><th>Expected / predicted</th>${cols.map(k => '<th>' + label(k) + '</th>').join('')}</tr></thead><tbody>${Object.entries(r.matrix).map(([k, v]) => `<tr><td>${label(k)}</td>${cols.map(c => '<td>' + (v[c] || 0) + '</td>').join('')}</tr>`).join('')}</tbody></table></article>
 <article class="scroll"><div class="between pad"><h2>Conversations</h2><select id="passLab"><option>All</option><option>Passed</option><option>Failed</option></select></div><div id="casesLab"></div></article>`;
        function cases() {
            const visible = r.rows.filter(v => val('passLab') === 'All' || v.passed === (val('passLab') === 'Passed'));
            el('casesLab').innerHTML = visible.map(v => `<details><summary>${esc(v.id)} · ${v.language} · ${v.passed ? 'Passed' : 'Failed'} · expected ${esc(v.expected.action)} / predicted ${esc(v.predicted.action)}</summary><pre>${esc(JSON.stringify({ expected: v.expected, predicted: v.predicted, mismatches: v.mismatch }, null, 2))}</pre>${bubbles(v.messages)}</details>`).join('') || '<p class="pad">No matching conversations</p>';
        }
        cases();
        el('passLab').onchange = cases;
    }
    function lab() {
        el('page').innerHTML = `<div class="between bar"><p>300 independent replays · Synthetic clock · No TMS writes</p><div class="tools">${btn('runLab', 'Run offline', true)}${btn('runAI', 'Run with AI')}</div></div><div id="scores"><article class="pad">Run the evaluation to see exact fields, errors, timings and costs.</article></div>`;
        async function run(ai) {
            el('scores').textContent = 'Running conversations…';
            try {
                const r = await request('report', { ai });
                report = r;
                mode = ai ? 'ai' : 'offline';
                if (tab === 8)
                    results();
            }
            catch (e) {
                if (el('scores'))
                    el('scores').textContent = String(e);
            }
        }
        on('runLab', () => run(false));
        on('runAI', () => run(true));
        results();
    }
    window.rescueLab = async (n) => { playing = false; try {
        if (n === 7)
            await simulator();
        else
            lab();
    }
    catch (e) {
        notify(String(e));
    } };
    async function init() {
        conf = await request('config');
        window.waLabel = conf.whatsapp ? 'configured' : 'disconnected';
        titles.push('Chat Simulator', 'Evaluation Lab');
        desc.push('Test multilingual delivery workflows and inspect each step.', 'Measure outcomes and compare individual conversation replays.');
        paths.push(paths[2], paths[4]);
        if (data)
            await render();
    }
    void init().catch(err => notify(err.message));
})();
