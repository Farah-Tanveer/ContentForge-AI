const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try{
  const page=await browser.newPage()
  await page.goto('http://127.0.0.1:8765')
  const prompts=['Client A','Readers','Guidance A','Client B','Readers','Guidance B']
  page.on('dialog',d=>d.accept(prompts.shift()))
  await page.click('#clients')
  for(let i=0;i<2;i++)await page.getByText('Add client').click()
  await page.click('.close')
  for(const [client,title,text] of [
   ['Client B','Excluded','Never include other clients'],
   ['Client A','Prior','> Editor note\nThe blue whale is the largest animal on the planet.'],
   ['Client A','Active',"Earth's biggest living creature is a blue whale."]
  ]){
   await page.click('#new')
   await page.selectOption('#client',{label:client})
   await page.fill('#topic',title)
   await page.fill('#body',text)
   await page.click('#save')
  }
  await page.click('#memory')
  await page.getByText('Compare meaning with a past project').click()
  assert.equal(await page.locator('#dialog button').count(),1)
  const sent=page.waitForRequest(r=>r.url().endsWith('/jobs'))
  await page.locator('#dialog button').click()
  const payload=(await sent).postData()
  assert.doesNotMatch(payload,/Never include|Editor note|Guidance|Client B/)
  await page.waitForSelector('.match')
  assert.match(await page.innerText('.match'),/Prior · line 2/)
  console.log('Client boundary, editor note exclusion and prior line provenance passed')
 }finally{await browser.close()}
})()
