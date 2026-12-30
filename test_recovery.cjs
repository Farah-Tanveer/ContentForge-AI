const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const {readFile}=require('node:fs/promises')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try{
  const page=await browser.newPage()
  await page.goto('http://127.0.0.1:8765')
  await page.click('#new')
  await page.fill('#topic','Recovery fixture')
  await page.click('summary')
  const phrase='A large whale swims through the deep water.'
  await page.fill('#references',phrase)
  await page.fill('#body',phrase)
  await page.click('#save')
  let runs=0
  page.on('request',r=>{if(r.url().endsWith('/jobs'))runs++})
  await page.click('#similarity')
  await page.waitForSelector('.job')
  await page.reload()
  const download=page.waitForEvent('download')
  await page.getByText('Download result').click()
  const file=await download
  const report=JSON.parse(await readFile(await file.path(),'utf8'))
  assert.equal(report.matches[0].exact,true)
  assert.equal(runs,1)
  assert.equal(await page.inputValue('#body'),phrase)
  await page.locator('.job button').last().click()
  await page.reload()
  assert.equal(await page.locator('.job').count(),0)
  console.log('Reload, download, no replay, no overwrite and clear passed')
 }finally{await browser.close()}
})()
