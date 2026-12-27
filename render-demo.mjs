import { DatabaseSync } from 'node:sqlite'
import { createServer } from 'node:http'

import { readFileSync, existsSync } from 'node:fs'
import app from './public-demo/dist/server/index.js'

const db = new DatabaseSync(process.env.DEMO_DB || '/tmp/redeliver-demo.sqlite')
db.exec(readFileSync('public-demo/drizzle/0000_demo.sql', 'utf8'))
export const DB = {
    prepare(sql) {
        const st = db.prepare(sql)
        let params = []
        return { bind(...values) { params = values; return this }, first: () => st.get(...params), all: () => ({ results: st.all(...params) }), run: () => st.run(...params) }
    }, batch(queries) { db.exec('BEGIN'); try { queries.forEach(q => q.run()); db.exec('COMMIT') } catch (e) { db.exec('ROLLBACK'); throw e } }
}
const origin = new URL(process.env.RENDER_EXTERNAL_URL).origin
const port = Number(process.env.PORT || 10000)
createServer(async (req, res) => {
    try {
        if (req.url === '/healthz') {
            res.writeHead(200)
            return res.end('ok')
        }
        if (!['GET', 'HEAD', 'POST'].includes(req.method)) {
            res.writeHead(405)
            return res.end()
        }
        let body = ''
        req.setEncoding('utf8')
        for await (const chunk of req) {
            body += chunk
            if (body.length > 4000) {
                res.writeHead(413)
                return res.end()
            }
        }
        const request = new Request(origin + req.url, {
            method: req.method === 'HEAD' ? 'GET' : req.method,
            headers: req.headers,
            body: body || undefined
        })
        // Use the hosted demo's visitor cookies and rules-only mode.
        const response = await app.fetch(request, { DB, LOCAL: false })
        const headers = Object.fromEntries(response.headers)
        headers['cache-control'] = 'private, no-store'
        res.writeHead(response.status, headers)
        res.end(req.method === 'HEAD' ? undefined : Buffer.from(await response.arrayBuffer()))
    } catch (error) {
        console.error('Demo request failed', error.name)
        res.writeHead(400)
        res.end('Invalid request')
    }
}).listen(port, '0.0.0.0', () => console.log('Demo listening on port', port))
