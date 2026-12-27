
process.env.TEST_DEMO='1'
process.env.DEMO_DB=':memory:'
const {DB}=await import('./local.js')
const {default:app}=await import('./public-demo/dist/server/index.js')
const {default:assert}=await import('node:assert/strict')
const {assist}=await import('./public-demo/agent.js')
const live=process.argv.includes('--live')
const env={DB,LOCAL:true,AGENT_API_KEY:live?process.env.AGENT_API_KEY:'mock',AI_MODEL:process.env.AI_MODEL}
async function api(path,body){
 const r=await app.fetch(new Request('http://localhost:3181/api'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{}),env)
 assert.equal(r.status,200)
 return r.json()
}
const {rows,slots}=await api('')
const chats=rows.filter(x=>x.status==='Waiting'&&!x.pending)
const send=(i,text,type='customer')=>api('/'+chats[i].id,{text,type})
let calls=0
if(!live)globalThis.fetch=async(url,opts)=>{
 calls++
 assert.equal(url,'https://openrouter.ai/api/v1/chat/completions')
 const req=JSON.parse(opts.body)
 assert.match(req.model,/:free$|^openrouter\/free$/)
 assert.doesNotMatch(opts.body,/SecretStreet|9876543210/)
 const prompt=req.messages[0].content
 const content=prompt.includes('in Telugu')?'ఏ రోజు డెలివరీ కావాలి?':prompt.includes('in Hindi')?'किस दिन डिलीवरी चाहिए?':'Which day works for delivery?'
 return Response.json({choices:[{message:{content}}]})
}
for(const [i,text,lang,script] of [[0,'I was busy at work','en',/[a-z]/i],[1,'मैं घर पर नहीं था','hi',/[ऀ-ॿ]/],[2,'నేను ఇంట్లో లేను','te',/[ఀ-౿]/]]){
 const t=Date.now()
 const c=await send(i,text)
 const last=c.messages.at(-1)
 console.log(lang,last.source||'local fallback',Date.now()-t+' ms')
 assert.equal(c.lang,lang)
 assert.equal(last.from,'Relay')
 assert.match(last.text,script)
 if(!live)assert.equal(last.source,'OpenRouter')
}
assert.equal((await send(2,'రేపు')).messages.at(-1).text.includes('సమయం'),true)
assert.equal((await send(3,slots[1]+' సాయంత్రం')).pending.action,'reattempt')
assert.equal((await send(3,'అవును')).status,'Rescued')
assert.equal((await send(4,'ఆన్‌లైన్‌లో చెల్లించాలి')).pending.action,'prepaid')
assert.equal((await send(5,'STOP')).status,'Stopped')
await send(6,'','take')
assert.equal((await send(6,'I was busy at work')).messages.at(-1).from,'Customer')
if(!live){
 assert.equal(calls,3)
 await assist(env,'busy at SecretStreet 9876543210','en')
 assert.equal(calls,4)
 globalThis.fetch=async()=>new Response('',{status:429})
 assert.match((await send(7,'मैं घर पर नहीं था')).messages.at(-1).text,/दोबारा/)
 globalThis.fetch=async()=>Response.json({choices:[{message:{content:'Can I offer you a discount?'}}]})
 assert.equal(await assist(env,'I was busy','en'),null)
}
console.log('Multilingual chat checks passed')

