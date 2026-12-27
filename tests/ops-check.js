// Read-only check against a running sandbox desk. Run node tests/ops-check.js.
import {chromium} from 'playwright'
import assert from 'node:assert/strict'

const browser=await chromium.launch({channel:'chrome',headless:true})
try {
    const base='http://127.0.0.1:3182'
    const page=await browser.newPage({viewport:{width:1600,height:1100}})
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.setDefaultTimeout(45000)
    const get=async path=>{
        const response=await page.request.get(base+path)
        assert.equal(response.status(),200)
        return response.json()
    }
    await page.goto(base,{waitUntil:'domcontentloaded'})
    await page.locator('#feedRows').waitFor()
    const [m,feed]=await Promise.all([get('/tms/metrics'),get('/tms/feed')])
    const t=m.totals
    assert.equal(t.total,new Set([...feed.rows,...feed.closed].map(r=>r.awb)).size)
    assert.equal(t.resolved,t.rescued+t.returned)
    for(const group of Object.values(m.groups)){
        for(const key of ['total','resolved','rescued','cod']){
            assert.equal(group.reduce((n,g)=>n+g[key],0),t[key])
        }
    }
    const navigate=i=>page.locator('nav button').nth(i).click()
    const corrected=feed.rows.find(r=>r.chatStatus==='Awaiting reattempt')
    if(corrected){
        await page.getByLabel('Search sandbox').fill(corrected.awb)
        const row=page.locator('#feedRows tr').filter({hasText:corrected.awb}).first()
        await row.getByText('Awaiting reattempt',{exact:true}).waitFor()
        await row.getByText('View Chat').click()
        await page.locator('#msg').waitFor()
        await page.locator('[data-option]').first().waitFor()
        console.log('Verified open address follow-up and editable conversation.')
    }
    for(const i of [0,4,5,6,7,8,3,1,2]){
        await navigate(i)
        await page.locator(['.opsCards','#feedRows','#conversation','#feedRows','.opsCards','.opsCards','#syncSetting','#labForm','#runLab'][i]).first().waitFor()
        assert.match(await page.locator('header .pill').innerText(),/TMS/)
        if(i===0){
            const values=await page.locator('.opsCards strong').allTextContents()
            assert.equal(values[0],t.total.toLocaleString('en-IN'))
            assert.equal(values[1],t.resolved.toLocaleString('en-IN'))
            assert.equal(values[3],t.contacted.toLocaleString('en-IN'))
        }
        if(i===4){
            const values=await page.locator('.opsCards strong').allTextContents()
            assert.equal(values[0],'₹'+t.cod.toLocaleString('en-IN'))
            assert.equal(values[1],'₹'+t.estimatedAvoided.toLocaleString('en-IN'))
            const file=page.waitForEvent('download')
            await page.getByText('Export Report',{exact:false}).first().click()
            const stream=await (await file).createReadStream()
            let csv=''
            for await(const chunk of stream)csv+=chunk.toString()
            assert.ok(csv.includes('"Resolved","'+t.resolved+'"'))
        }
    }
    await navigate(0)
    await page.locator('.opsCards').waitFor()
    await page.locator('header .tools button').first().click()
    await page.locator('#start').fill('1999-01-01')
    await page.locator('#end').fill('1999-01-02')
    await page.getByText('Apply dates').click()
    await page.locator('.opsCards').waitFor()
    assert.equal(await page.locator('.opsCards strong').first().innerText(),'0')
    assert.deepEqual(errors,[])
    console.log('Verified all nine views, aggregate totals, date filtering and CSV export.')
    console.log(t)
} finally {await browser.close()}

