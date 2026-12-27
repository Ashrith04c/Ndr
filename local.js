import { DatabaseSync } from 'node:sqlite'
import { createServer } from 'node:http'
import { startupError } from './startup.js'
import { readFileSync, existsSync } from 'node:fs'
import app from './public-demo/dist/server/index.js'
if (existsSync('.env')) process.loadEnvFile('.env')
const db = new DatabaseSync(process.env.DEMO_DB || 'reference.sqlite')
db.exec(readFileSync('public-demo/drizzle/0000_demo.sql', 'utf8'))
export const DB = {
    prepare(sql) {
        const st = db.prepare(sql)
        let params = []
        return { bind(...values) { params = values; return this }, first: () => st.get(...params), all: () => ({ results: st.all(...params) }), run: () => st.run(...params) }
    }, batch(queries) { db.exec('BEGIN'); try { queries.forEach(q => q.run()); db.exec('COMMIT') } catch (e) { db.exec('ROLLBACK'); throw e } }
}
if (!process.env.TEST_DEMO) createServer(async (req, res) => {
    try {
        if (!['localhost:3181', '127.0.0.1:3181'].includes(req.headers.host)) throw Error()
        let body = ''; req.setEncoding('utf8'); for await (let chunk of req) { body += chunk; if (body.length > 4000) throw Error() }
        const request = new Request('http://' + req.headers.host + req.url, { method: req.method, headers: req.headers, body: body || undefined })
        const r = await app.fetch(request, { DB, LOCAL: true, AGENT_API_KEY: process.env.AGENT_API_KEY, AI_MODEL: process.env.AI_MODEL })
        res.writeHead(r.status, Object.fromEntries(r.headers)); res.end(Buffer.from(await r.arrayBuffer()))
    } catch { res.writeHead(400); res.end('Invalid request') }
}).once('error', startupError).listen(3181, '127.0.0.1', () => console.log('Dashboard running at http://127.0.0.1:3181  (Ctrl+C to stop)'))
