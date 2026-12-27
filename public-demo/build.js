
const { readFileSync, writeFileSync, mkdirSync, cpSync } = await import('node:fs')
const read = path => readFileSync(path, 'utf8').replace(/^\uFEFF/, '')
mkdirSync('dist/server', { recursive: true })
cpSync('.openai/hosting.json', 'dist/.openai/hosting.json')
cpSync('drizzle', 'dist/drizzle', { recursive: true })
const assets = { '/': ['text/html; charset=utf-8', read('index.html')], '/app.js': ['text/javascript; charset=utf-8', read('app.js')], '/style.css': ['text/css; charset=utf-8', read('style.css')], '/inter-latin-wght-normal.woff2': ['font/woff2', readFileSync('inter-latin-wght-normal.woff2', 'base64')], '/LICENSE': ['text/plain', read('LICENSE')] }
writeFileSync('dist/server/index.js', 'const assets=' + JSON.stringify(assets) + ';\n' + ['flow.js', 'seed.js', 'agent.js', 'worker.js'].map(read).join('\n'))

