
async function update(c,type,text,cfg,env){
 const add=(from,text)=>{c.updated=Date.now();c.messages.push({from,text,time:c.updated});delete c.caption}
 if(type==='customer'&&stop(text)){add('Customer',text);c.status='Stopped';c.outcome='opt_out';c.pending=null;return}
 if(type==='outreach'&&view(c).eligible){
 if(c.status==='Queued'){c.status='Waiting';add('Relay',say(c,'start'))}
 else{c.reminded=true;add('Relay',say(c,'reminder'))}
 c.activity=Date.now();return
 }
 if(!['Waiting','Needs agent','Agent'].includes(c.status))throw Error('Conversation locked')
 if(type==='take'){c.status='Agent';c.pending=null;return}
 if(type==='release'){c.status='Waiting';c.activity=Date.now();return}
 if(type==='agent'&&c.status==='Agent'&&text&&!forbidden.test(text)){add('Agent',text);return}
 if(type==='propose'&&['rto','prepaid','reattempt'].includes(text)){
 if(text==='prepaid'&&!cfg.upi)throw Error('Payment links disabled')
 c.status='Waiting';c.activity=Date.now()
 c.pending=text==='reattempt'?null:{action:text}
 add('Agent',c.pending?say(c,'ask')+' · '+say(c,text)+'?':say(c,'invalid'));return
 }
 if(type!=='customer'||!text)throw Error('Check message or takeover status')
 add('Customer',text);c.activity=Date.now()
 if(c.status==='Agent')return
 let p=decide(c,text)
 if(p.action==='welcome'){add('Relay',say(c,'welcome'));return}
 if(env.LOCAL&&['retry','redirect'].includes(p.action)){
 const reply=await assist(env,text,c.lang)
 if(reply){c.pending=null;c.status='Waiting';add('Relay',reply);c.messages.at(-1).source='OpenRouter';return}
 }
 c.pending=null
 if(p.action==='close_politely'){c.status='Closed';add('Relay',say(c,'end'));return}
 if(p.action==='prepaid'&&!cfg.upi){add('Relay',say(c,'unavailable'));c.status='Needs agent';return}
 if(p.confirmed){
 if(p.action==='reattempt'&&!slots().includes(p.body.date)){add('Relay',say(c,'invalid'));return}
 c.status=p.action==='rto'?'Returned':'Rescued';c.result=p;c.outcome=p.action
 if(p.action==='address_update')c.pin=p.body.pincode
 add('Relay',say(c,'done'));return
 }
 if(['reattempt','address_update','rto','prepaid'].includes(p.action)){
 if(p.action==='address_update'&&!['400053','560038','500081','600040','110016','411021','800001','226010'].includes(p.body.pincode)){add('Relay',say(c,'address'));return}
 c.status='Waiting';c.pending=p;add('Relay',say(c,'ask')+' · '+describe(c,p)+'?')
 }else{
 if(p.action==='redirect')c.status='Needs agent'
 add('Relay',say(c,['invalid','address','retry','need_time','need_day'].includes(p.action)?p.action:'redirect'))
 }
}
async function records(db){
 const query=db.prepare('SELECT body FROM demo_seed ORDER BY part')
 let rows=(await query.all()).results
 if(!rows.length){
 const t=Date.now()
 await db.batch(Array.from({length:20},(_,i)=>db.prepare('INSERT OR IGNORE INTO demo_seed(part,body) VALUES(?,?)').bind(i,JSON.stringify(Array.from({length:100},(_,j)=>generateDemo(i*100+j,t))))))
 rows=(await query.all()).results
 }
 return rows.flatMap(r=>JSON.parse(r.body))
}
async function handle(request,env){
 const path=new URL(request.url).pathname
 if(Object.hasOwn(assets,path))return new Response(path.endsWith('.woff2')?Uint8Array.from(atob(assets[path][1]),v=>v.charCodeAt(0)):assets[path][1],{headers:{'content-type':assets[path][0]}})
 const db=env.DB
 const post=request.method==='POST'
 if(post&&(!request.headers.get('content-type')?.startsWith('application/json')||request.headers.get('origin')&&request.headers.get('origin')!==new URL(request.url).origin))return new Response('Invalid request',{status:403})
 const session=env.LOCAL?'local':request.headers.get('cookie')?.match(/(?:^|; )ndr=([a-f0-9-]{36})(?:;|$)/)?.[1]||crypto.randomUUID()
 const headers={'cache-control':'no-store'}
 if(!env.LOCAL)headers['set-cookie']='ndr='+session+'; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=86400'
 const json=(v,status=200)=>Response.json(v,{status,headers})
 if(path==='/sync')return json({connection:'Local simulation'})
 if(!path.startsWith('/api')&&path!=='/config')return json({error:'Not found'},404)
 const read=async id=>await db.prepare('SELECT body FROM demo_edits WHERE visitor=? AND id=?').bind(session,id).first()
 async function put(id,obj){await db.prepare('INSERT OR REPLACE INTO demo_edits(visitor,id,body,updated) VALUES(?,?,?,?)').bind(session,id,JSON.stringify(obj),Date.now()).run()}
 try{
 let input={}
 if(post){
 const raw=await request.text();if(raw.length>4000)throw Error('Too long')
 input=JSON.parse(raw)
 }
 const config=JSON.parse((await read('settings'))?.body||'null')||{delay:15,upi:true,number:''}
 if(path==='/config'&&post){
 const {delay,upi,number}=input
 if(![0,5,10,15,20,25].includes(delay)||typeof upi!=='boolean'||typeof number!=='string'||!/^[+0-9 ()-]{0,22}$/.test(number))throw Error('Invalid settings')
 await put('settings',{delay,upi,number});return json({delay,upi,number})
 }
 if(path==='/api'){
 const base=await records(db)
 const edits=(await db.prepare('SELECT id,body FROM demo_edits WHERE visitor=?').bind(session).all()).results
 const changes=new Map(edits.map(r=>[r.id,JSON.parse(r.body)]))
 const rows=base.map(x=>view(changes.get(x.awb)||x))
 return json({live:false,reference:true,hosted:!env.LOCAL,connection:'Local simulation',agent:!!env.AGENT_API_KEY,config,slots:slots(),rows})
 }
 const id=path.slice(5)
 if(!/^DLV\d+$/.test(id))return json({error:'Unknown shipment'},404)
 const edit=await read(id)
 const c=edit?JSON.parse(edit.body):(await records(db)).find(x=>x.awb===id)
 if(!c)return json({error:'Unknown shipment'},404)
 if(post){
 if(c.messages.length>120)throw Error('Demo chat limit reached')
 const text=String(input.text||'').trim().slice(0,600)
 delete c.suggestion
 await update(c,input.type,text,config,env)
 // An in-flight model request must never overwrite a later takeover or STOP.
 if(env.LOCAL){
 const latest=await read(id)
 if(latest?.body!==edit?.body){
 const current=JSON.parse(latest.body)
 if(input.type!=='customer'||!stop(text))return json(current)
 await update(current,input.type,text,config,env)
 await put(id,current)
 return json(current)
 }
 }
 await put(id,c)
 if(!env.LOCAL&&Math.random()<.03)await db.prepare('DELETE FROM demo_edits WHERE updated<?').bind(Date.now()-86400000).run()
 }
 return json(c)
 }catch(e){return json({error:e.message},400)}
}

export default {fetch:handle}

