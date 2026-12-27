// The dashboard uses the existing Render training service. No credentials are stored here.
const backend = 'https://redeliver-app.onrender.com'
export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'private, no-store')
  const { route, start, end } = req.query
  if (typeof route !== 'string' || !/^(api(\/DLV\d+)?|config|sync|healthz|(lab|tms)(\/[a-zA-Z0-9_.-]+)+)$/.test(route)
      || route.split('/').some(part => part === '.' || part === '..')) return res.status(404).end()
  const post = req.method === 'POST'
  if (!post && req.method !== 'GET') return res.status(405).end()
  if (post && (req.headers.origin !== 'https://' + req.headers.host ||
      req.headers['content-type']?.split(';')[0] !== 'application/json')) return res.status(403).end()
  const url = new URL('/' + route, backend)
  if (typeof start === 'string') url.searchParams.set('start', start)
  if (typeof end === 'string') url.searchParams.set('end', end)
  try {
    const upstream = await fetch(url, {
      method: req.method, redirect: 'error', signal: AbortSignal.timeout(90000),
      headers: post ? { 'content-type': 'application/json' } : {},
      body: post ? JSON.stringify(req.body) : undefined
    })
    for (const name of ['content-type','content-disposition']) {
      if (upstream.headers.has(name)) res.setHeader(name, upstream.headers.get(name))
    }
    res.status(upstream.status).end(Buffer.from(await upstream.arrayBuffer()))
  } catch {
    res.status(502).json({detail:'The dashboard service is unavailable. Please try again shortly.'})
  }
}
