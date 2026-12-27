import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
mkdirSync('dist', { recursive: true })
for (const file of ['app.js','style.css','inter-latin-wght-normal.woff2','LICENSE']) {
  copyFileSync('public-demo/' + file, 'dist/' + file)
}
for (const file of ['lab.js','lab.css']) copyFileSync('ui/' + file, 'dist/' + file)
const html = readFileSync('public-demo/index.html','utf8')
  .replace('</head>', '<link rel="stylesheet" href="/lab.css"></head>')
  .replace('</body>', '<script src="/lab.js"></script></body>')
writeFileSync('dist/index.html', html)
