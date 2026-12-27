import {decide} from './flow.js'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import test from 'node:test'
test('300 labeled conversations on a weekday',()=>{
let errors=[]
for(let x of readFileSync('data/sample_conversations.jsonl','utf8').trim().split('\n').map(JSON.parse)){
 let c={address:{city:x.city}},p
 for(let t of x.customer_turns){p=decide(c,t,Date.parse('2026-12-21'));c.pending=p}
 if(!p)continue
 let g=x.gold
 if(p.action!==g.action||(['prepaid','rto','reattempt','address_update'].includes(g.action)&&!p.confirmed)||['slot','line1','landmark','pincode'].some(k=>g[k]&&p.body?.[k]!==g[k])||g.slot&&p.body?.date!=='2026-12-'+(21+g.day_offset))errors.push(x.conversation_id)
}
assert.deepEqual(errors,[])
})

import {followUp,slots} from './flow.js'
test('silent fixtures get exactly one reminder then handoff',()=>{
 let count=0
 for(let x of readFileSync('data/sample_conversations.jsonl','utf8').trim().split('\n').map(JSON.parse)){
 if(x.customer_turns.length)continue
 count++
 assert.equal(x.gold.action,'no_reply')
 let c={started:0,status:'Waiting'}
 assert.equal(followUp(c,1799999),undefined)
 assert.equal(followUp(c,1800000),'reminder')
 assert.equal(followUp(c,3600000),'handoff')
 assert.equal(followUp(c,5400000),undefined)
 assert.equal(c.status,'Needs agent')
 }
 assert.equal(count,21)
})
test('Sunday and day four unavailable in IST',()=>assert.deepEqual(slots(Date.parse('2026-12-25T20:00Z')),['2026-12-26','2026-12-28','2026-12-29']))
