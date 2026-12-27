import {defineConfig} from '@playwright/test'
export default defineConfig({
 testDir:'tests',testMatch:'browser.spec.js',timeout:90000,
 use:{baseURL:'http://127.0.0.1:3182',channel:process.env.BROWSER_CHANNEL||'chrome',viewport:{width:1600,height:1100}},
 webServer:{command:process.platform==='win32'?'.venv\\Scripts\\python.exe launch.py':'python launch.py',url:'http://127.0.0.1:3182/lab/config',reuseExistingServer:false,timeout:90000,env:{AGENT_DB:':memory:',DEMO_DB:':memory:',WHATSAPP_ENABLED:'false',DATABASE_URL:'',REDIS_URL:'',AGENT_API_KEY:'',TMS_KEY:''}}
})
