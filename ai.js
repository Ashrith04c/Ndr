import { assist } from './public-demo/agent.js'
export async function understand(text, reason = '', lang = 'en', report) {
    const reply = await assist(process.env, text, lang, report)
    return reply ? { reply, lang } : null
}
