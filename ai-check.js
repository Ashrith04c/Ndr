import { existsSync } from 'node:fs'
import { understand } from './ai.js'
if (existsSync('.env')) process.loadEnvFile('.env')
console.log('Key loaded:', Boolean(process.env.AGENT_API_KEY))
for (const [lang, text] of [['en', 'I was busy at work'], ['hi', 'मैं घर पर नहीं था'], ['te', 'నేను ఇంట్లో లేను']]) {
    const start = Date.now()
    let status = 'local fallback'
    const result = await understand(text, '', lang, message => status = message)
    console.log(lang, status, Date.now() - start + 'ms')
    if (!result) process.exitCode = 1
}
