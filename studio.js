const $ = id => document.getElementById(id)
const paths = {
 plus:'M5 12h14M12 5v14',studio:'M3 3h18v18H3zM9 3v18M9 10h12',
 folder:'M2 5h8l3 3h9v12H2z',users:'M10 12a4 4 0 1 0 0-8 4 4 0 1 0 0 8M3 21a7 7 0 0 1 14 0M17 5q6 4 0 7M18 15q4 1 4 6',
 save:'M4 3h13l4 4v14H3V3zM8 3v6h8V3M8 21v-7h8v7',
 download:'M12 3v12m-5-5 5 5 5-5M4 15v6h16v-6',
 sliders:'M3 7h5m4 0h9M3 17h10m4 0h4M8 4v6h4V4zM13 14v6h4v-6z',
 spark:'M10 3Q10 12 2 13Q10 14 10 22Q11 14 19 13Q11 12 10 3M19 2v6M16 5h6',
 edit:'M4 16 17 3l4 4L8 20l-5 1zM14 6l4 4',eye:'M2 12Q12-3 22 12Q12 27 2 12M15 12a3 3 0 1 0-6 0 3 3 0 1 0 6 0',
 check:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M7 12l4 4 6-8',
 undo:'M4 4v7h7M4 11Q18-2 21 13Q22 21 10 20',
 copy:'M8 8h13v13H8zM4 16H3V3h13v1'
}
document.querySelectorAll('[data-i]').forEach(el=>{
 el.insertAdjacentHTML('afterbegin','<svg width="17" height="17" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="'+paths[el.dataset.i]+'"/></svg>')
})
const fields='mode topic audience tone length instructions references required banned body operation provider'.split(' ')
const brief=()=>Object.fromEntries(fields.map(k=>[k,$(k).value]))
const defaults=brief(), body=$('body'), dialog=document.querySelector('dialog')
let currentBrief=null, evidence={}
let lastSources='',pendingSources=[]
for(const operation of ['Research','Feedback','Rewrite','Resize','Grammar']){
 const el=document.createElement('label')
 const box=document.createElement('input')
 box.type='checkbox'
 box.value=operation
 el.append(box,' '+operation)
 $('additional').append(el)
}
let db=JSON.parse(localStorage.getItem('forge1')||'{"projects":[],"clients":[]}'), id, previous, timer, revision=0
function message(title,text=''){
 $('title').textContent=title
 $('dialog').textContent=text
 dialog.showModal()
}
function button(parent,label,action){
 const el=document.createElement('button')
 el.textContent=label
 el.onclick=action
 parent.append(el)
}
function persist(){
 localStorage.setItem('forge1',JSON.stringify(db))
 recent()
}
function recent(){
 renderHome()
 $('list').replaceChildren()
 db.projects.filter(p=>!p.sample).slice(0,5).forEach(p=>button($('list'),p.topic,()=>openProject(p)))
}
function options(selected){
 $('client').replaceChildren(new Option('Independent project',''),...db.clients.map(c=>new Option(c.name,c.id)))
 $('client').value=selected||''
}
function openProject(p={},force=false){
 if(!force && $('status').textContent==='Unsaved' && !confirm('Discard unsaved changes?')) return
 dialog.close()
 document.body.classList.remove('landing')
 id=p.id
 $('video').value=''
 $('query').value=''
 $('scope').selectedIndex=0
 document.querySelectorAll('#additional input').forEach(el=>el.checked=false)
 $('mediaStatus').textContent=''
 evidence={...p.evidence}
 previous=undefined
 fields.forEach(k=>$(k).value=p[k]??defaults[k])
 lastSources=$('references').value
 pendingSources=p.pendingSources||[]
 $('provider').value='Local'
 $('color').value=p.color||'Yellow'
 $('style').value=p.style||'Sources'
 options(p.client)
 $('cover').hidden=!p.sample
 view(false)
 update(false)
 $('status').textContent=p.sample?'Example':id?'Saved locally':'New project'
 $('paper').scrollTop=0
 window.scrollTo(0,0)
}
$('new').onclick=()=>openProject()
$('studio').onclick=showHome
$('save').onclick=()=>{
 if(!$('topic').value.trim())return message('Add a title before saving')
 id ||= crypto.randomUUID()
 const project={...brief(),id,color:$('color').value,client:$('client').value,sample:!$('cover').hidden}
 const lines=new Set(project.references.split('\n'))
 project.style=$('style').value
 project.pendingSources=pendingSources
 project.evidence=Object.fromEntries(Object.entries(evidence).filter(([key])=>lines.has(key)))
 db.projects=[project,...db.projects.filter(p=>p.id!==id)]
 persist()
 $('status').textContent='Saved locally'
}
$('projects').onclick=()=>{
 message('Projects',db.projects.length?'':'Save your first project to see it here.')
 button($('dialog'),'Backup & restore',backupPanel)
 db.projects.forEach(p=>{
  const row=document.createElement('div')
  row.className='row'
  $('dialog').append(row)
  button(row,p.topic,()=>openProject(p))
  button(row,'Delete',()=>{
   if(!confirm('Delete this saved project?')) return
   for(const [key,ticket] of Object.entries(savedJobs())){
    if(ticket.project===p.id)discardJob(key)
   }
   db.projects=db.projects.filter(x=>x.id!==p.id)
   if(id===p.id){
    id=undefined
    $('status').textContent='Unsaved'
   }
   persist()
   $('projects').click()
  })
 })
}
function profile(c){
 const name=prompt('Client alias',c?.name||'')?.trim()
 if(!name)return
 const audience=prompt('Default audience',c?.audience||'')
 if(audience===null)return
 const instructions=prompt('Writing guidelines',c?.instructions||'')
 if(instructions===null)return
 const item={...c,name,audience,instructions,id:c?.id||crypto.randomUUID()}
 if(c&&c.instructions!==instructions)item.history=[...(c.history||[]),c.instructions]
 db.clients=[item,...db.clients.filter(x=>x.id!==item.id)]
 persist()
 options($('client').value)
 $('clients').click()
}
$('clients').onclick=()=>{
 message('Clients','Saved in this browser. Select a client on a new project to apply defaults.')
 button($('dialog'),'Add client',()=>profile())
 db.clients.forEach(c=>{
  const row=document.createElement('div')
  row.className='row'
  $('dialog').append(row)
  button(row,c.name,()=>profile(c))
  button(row,'Delete',()=>{
   if(db.projects.some(p=>p.client===c.id))return message('Delete linked projects first')
   if($('client').value===c.id)return message('Close the current client project first')
   if(!confirm('Delete this profile?'))return
   db.clients=db.clients.filter(x=>x.id!==c.id)
   persist()
   options($('client').value)
   $('clients').click()
  })
 })
}
let selected=''
$('client').onchange=()=>{
 const next=$('client').value
 if($('status').textContent==='Unsaved' &&
    !confirm('Start a blank project for this client? Unsaved changes will be lost.')){
  $('client').value=selected
  return
 }
 const c=db.clients.find(x=>x.id===next)
 openProject(assignment(c),true)
}
async function request(action,consent=false,content=body.value){
 const extra_edits=action==='write'&&!$('combine').hidden?
  Array.from(document.querySelectorAll('#additional input:checked'),el=>el.value):[]
 const send=action==='originality'||(action==='write'&&$('provider').value==='Azure')?background:fetch
 const response=await send('/api',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({action,brief:{...brief(),body:content,consent,extra_edits},color:$('color').value,
  style:$('style').value,evidence:action==='export'&&$('style').value!=='Sources'?evidence:undefined})})
 if(!response.ok)throw Error((await response.json()).error)
 return action==='export'?response.blob():response.json()
}
function view(preview){
 $('editor').classList.toggle('active',!preview)
 $('preview').classList.toggle('active',preview)
 body.hidden=document.querySelector('.tools').hidden=preview
 $('render').hidden=!preview
 $('render').replaceChildren()
 if(preview)for(const line of body.value.split('\n')){
  const tag=line.startsWith('# ')?'h3':line.startsWith('> ')?'blockquote':'div'
  const el=document.createElement(tag)
  el.textContent=tag==='div'?line||' ':line.slice(2)
    if(currentBrief && $('topic').value===currentBrief.topic){
     const pattern=new RegExp('\\b('+currentBrief.exercises.join('|')+'|[A-Z]{3,})\\b','g')
     const parts=el.textContent.split(pattern)
     el.replaceChildren()
     parts.forEach((part,i)=>{
      if(i%2===0)el.append(part)
      else{
       const mark=document.createElement('mark')
       mark.textContent=part
       mark.className=currentBrief.exercises.includes(part)?'exercise':'power'
       el.append(mark)
      }
     })
    }
    $('render').append(el)
 }
 else resize()
 $('jumps')?.remove()
 if(preview&&currentBrief&&$('topic').value===currentBrief.topic){
  const nav=document.createElement('div')
  nav.id='jumps'
  for(const name of currentBrief.exercises){
   const target=Array.from($('render').querySelectorAll('mark')).find(el=>el.textContent===name)
   if(target)button(nav,name,()=>target.scrollIntoView({behavior:'smooth',block:'center'}))
  }
  $('render').before(nav)
 }
}
function resize(){
 body.style.height='auto'
 body.style.height=Math.max(350,body.scrollHeight+10)+'px'
}
$('editor').onclick=()=>view(false)
$('preview').onclick=()=>view(true)
window.onresize=resize
function update(dirty=true){
 const sources=$('references').value
 pendingSources=changedCitations(body.value,lastSources,sources,pendingSources)
 lastSources=sources
 $('sourceAlert').hidden=!pendingSources.length
 selected=$('client').value
 $('memory').hidden=!selected
 const version=++revision
 if(dirty)$('status').textContent='Unsaved'
 document.querySelector('h1').textContent=$('topic').value||'Untitled project'
 $('undo').disabled=previous===undefined
 const op=$('operation').value
 $('scopeLabel').hidden=['Draft','Review','Format'].includes(op)
 $('combine').hidden=$('scopeLabel').hidden||$('provider').value!=='Azure'
 $('generate').lastChild.textContent={Draft:'Generate draft',Review:'Run checks',Format:'Export DOCX',Grammar:'Correct grammar',Rewrite:'Rewrite text',Resize:'Adjust length',Feedback:'Apply feedback',Research:'Update from sources'}[op]
 $('hint').textContent=['Review','Format'].includes(op)?'Runs locally':$('provider').value==='Azure'?'Requires approval for each request':op==='Draft'?'Local starter template · No AI calls':'Limited local substitutions'
 resize()
 clearTimeout(timer)
 timer=setTimeout(async()=>{
  const result=await request('check')
  if(version!==revision)return
  $('words').textContent=result.words+' words'
  $('words').classList.toggle('met',String(result.words)===$('length').value)
  $('time').textContent=Math.ceil(result.words/145)+' min read'
 },220)
}
document.addEventListener('input',e=>{
 if(e.target.id==='topic')$('cover').hidden=true
 if(!dialog.contains(e.target)&&!['client','upload','query','media','video'].includes(e.target.id))update()
})
$('upload').onchange=async e=>{
 const version=revision
 const files=[...e.target.files]
 if(files.reduce((n,f)=>n+f.size,0)>500000)return message('Choose less than 500 KB of text')
 const skipped=[]
 e.target.value=''
 const text=await Promise.all(files.map(async f=>{
  if(!/\.(pdf|docx|png|jpe?g)$/i.test(f.name))return f.text()
  const payload=await new Promise((resolve,reject)=>{
   const reader=new FileReader()
   reader.onload=()=>resolve(reader.result.split(',')[1])
   reader.onerror=()=>reject(reader.error)
   reader.readAsDataURL(f)
  })
  const response=await background('/api',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({action:'extract',name:f.name,payload})})
  const result=await response.json()
  if(!response.ok)throw Error(result.error)
  if(result.skipped.length)skipped.push(f.name+' · '+result.skipped.join(', '))
  return result.text
 }))
 if(version!==revision)return
 const lines=text.map((value,i)=>{
  if(!/\.(srt|vtt)$/i.test(files[i].name))return value
  const cues=captions(value)
  if(!cues.length)throw Error('No valid caption intervals in '+files[i].name)
  return cues.map(c=>files[i].name+' | '+c.start+' --> '+c.end+' | '+c.quote).join('\n')
 })
 $('references').value=[$('references').value,...lines].filter(Boolean).join('\n')
 if(skipped.length)message('Pages without readable text',skipped.join('\n'))
 update()
}
$('find').onclick=()=>{
 const term=$('query').value.toLowerCase().trim()
 const hits=[]
 $('references').value.split('\n').forEach((line,i)=>{
  const [source,interval,...text]=line.split(' | ')
  if(!interval||!text.length||!text.join(' ').toLowerCase().includes(term))return
  const cue=captions(interval+'\n'+text.join(' | '))[0]
  if(cue)hits.push({...cue,source,n:i+1})
 })
 message('Clip candidates',hits.length?hits.length+' matches. Showing up to 30. Verify visuals and rights before use.':'No matching captions. Upload a permitted SRT or VTT file.')
 for(const hit of hits.slice(0,30)){
  const row=document.createElement('div')
  row.className='row'
  $('dialog').append(row)
  let url
  try{url=clipLink($('video').value,hit.start)}
  catch(error){return message('Check video link',error.message)}
  const label=hit.source+' · '+hit.start+' – '+hit.end
  button(row,label+' · '+hit.quote,()=>{
   if(url&&!confirm('Confirm that '+hit.source+' belongs to this video: '+url))return
   dialog.close()
   view(false)
   const pos=body.value.lastIndexOf('\n',body.selectionStart-1)+1
   body.setRangeText('> Clip candidate · '+label+' ['+hit.n+'] · Verify visuals'+(url?' '+url:'')+'\n',pos,pos,'end')
   body.focus()
   update()
  })
  if(url){
   const link=document.createElement('a')
   link.href=url
   link.target='_blank'
   link.rel='noopener noreferrer'
   link.textContent='Review video'
   row.append(link)
  }
 }
}
$('checks').onclick=async()=>{
 const result=await request('check')
 message('Document checks',[result.words+' narration words',...result.warnings,
 'Checks cover length, phrase rules, numbered source lines and exact eight-word overlap with pasted references. Facts, rights and originality require review.'].join('\n\n'))
}
$('generate').onclick=async()=>{
 const op=$('operation').value
 if(op==='Review')return $('checks').click()
 if(op==='Format')return $('export').click()
 const cloud=$('provider').value==='Azure'
 const partial=!$('scopeLabel').hidden&&$('scope').selectedIndex===1
 const start=body.selectionStart,end=body.selectionEnd
 if(partial&&(body.hidden||start===end))return message('Select a passage in the editor first')
 if(!cloud&&['Resize','Feedback','Research'].includes(op))return message('Azure required','These revisions need a configured Azure deployment.')
 if(cloud&&!confirm('Send this brief, draft and all references to your Azure deployment for one potentially billable request?'))return
 const version=revision
 $('generate').disabled=true
 $('generate').lastChild.textContent='Writing…'
 try{
  const result=await request('write',cloud,partial?body.value.slice(start,end):body.value)
  if(version!==revision)return message('The brief changed. Run again to apply changes.')
  if(result.questions.length)return message('Before writing',result.questions.join('\n'))
  previous=body.value
  if(partial)body.setRangeText(result.body,start,end,'select')
  else body.value=result.body
  view(false)
  update()
  $('paper').scrollTop=0
  if(result.report?.warnings.length)
   message(partial?'Check revised selection':'Check generated document',result.report.warnings.join('\n'))
  if(innerWidth<820)document.querySelector('article').scrollIntoView()
 }finally{
  $('generate').disabled=false
  update($('status').textContent==='Unsaved')
 }
}
$('undo').onclick=()=>{
 body.value=previous
 previous=undefined
 view(false)
 update()
}
$('copy').onclick=async()=>{
 await navigator.clipboard.writeText(body.value)
 message('Copied to clipboard')
}
$('export').onclick=async()=>{
 if(pendingSources.length)return $('trace').click()
 const link=document.createElement('a')
 const ready=currentBrief&&body.value===currentBrief.body&&$('topic').value===currentBrief.topic
 if(!ready&&currentBrief&&$('topic').value===currentBrief.topic&&!confirm('This draft has changed. Export the edited text with standard formatting instead of the original highlighted client document?'))return
 link.href=URL.createObjectURL(ready?await clientFile('clientDocument'):await request('export'))
 link.download=($('topic').value||'ContentForge')+'.docx'
 link.click()
 setTimeout(()=>URL.revokeObjectURL(link.href),30000)
}
for(const [key,value] of Object.entries({heading:'# ',note:'> '})){
 $(key).onclick=()=>{
  const pos=body.value.lastIndexOf('\n',body.selectionStart-1)+1
  body.setRangeText(value,pos,pos,'end')
  body.focus()
  update()
 }
}
window.onunhandledrejection=e=>message('Unable to complete request',e.reason.message)
window.onbeforeunload=e=>{if($('status').textContent==='Unsaved')e.preventDefault()}
recent()


function sourceCard(item,results){
 const card=document.createElement('div')
 card.className='source'
 const link=document.createElement('a')
 link.href=item.url
 link.target='_blank'
 link.rel='noopener noreferrer'
 link.textContent=item.title
 const p=document.createElement('p')
 p.textContent=[item.journal,item.year,item.excerpt].filter(Boolean).join(' · ')
 card.append(link,p)
 results.append(card)
 button(card,'Add to sources',e=>{
  const ref=$('references')
  const line=[item.title,item.authors,item.year,item.url,'Accessed '+item.accessed,item.excerpt].filter(Boolean).join(' | ')
  const lines=ref.value?ref.value.split('\n'):[]
  let index=lines.findIndex(l=>l.split(' | ').includes(item.url))
  if(index<0){
   index=lines.push(line)-1
   ref.value=lines.join('\n')
   evidence[line]=item
   update()
  }
  e.currentTarget.textContent='In sources ['+(index+1)+']'
  e.currentTarget.disabled=true
 })
}
$('research').onclick=()=>{
 message('Research topic','Only the search phrase goes to Wikipedia and Europe PMC. Use public keywords. Review excerpts before citing.')
 const input=document.createElement('input')
 input.maxLength=180
 input.placeholder='Search phrase'
 input.value=$('topic').value.slice(0,180)
 const results=document.createElement('div')
 $('dialog').append(input)
 button($('dialog'),'Search public sources',async event=>{
  const query=input.value.trim()
  if(query.length<2){results.textContent='Enter at least two characters.';return}
  const trigger=event.currentTarget
  trigger.disabled=true
  results.textContent='Searching…'
  try{
   const response=await background('/api',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({action:'research',query})})
   if(!response.ok){results.textContent=(await response.json()).error;return}
   const {sources,warnings}=await response.json()
   results.textContent=[...warnings,sources.length?'':'No excerpts found. Try different keywords.'].join('\n')
   sources.forEach(item=>sourceCard(item,results))
  }catch{results.textContent='Search unavailable. Check the studio server.'}
  finally{trigger.disabled=false}
 })
 $('dialog').append(results)
 input.focus()
}

$('cite').onclick=()=>{
 const pos=body.selectionEnd
 const lines=$('references').value.split('\n')
 message('Insert citation',lines.some(l=>l.trim())?'Choose a source to cite at the cursor.':'Add a source through Research topic or Sources & guidelines first.')
 lines.forEach((line,i)=>{
  if(!line.trim())return
  const row=document.createElement('div')
  row.className='row'
  $('dialog').append(row)
  button(row,'['+(i+1)+'] '+line.slice(0,140),()=>{
   dialog.close()
   body.setRangeText('['+(i+1)+']',pos,pos,'end')
   body.focus()
   update()
  })
 })
}
$('sourceAlert').onclick=()=>$('trace').click()
$('trace').onclick=()=>{
 const lines=$('references').value.split('\n')
 message('Evidence map','Links show source references only. Check each passage against the original before publication.')
 if(pendingSources.length){
  const warning=document.createElement('p')
  warning.textContent='Changed or missing sources: '+pendingSources.map(n=>'['+n+']').join(', ')+'. Review the links below before export.'
  $('dialog').append(warning)
 }
 for(const passage of body.value.split(/\n|(?<=[.!?])\s+(?=[A-Z])/)){
  if(!passage.trim()||(/^(#|>) /.test(passage)&&!citationsIn(passage).size))continue
  const card=document.createElement('div')
  card.className='source'
  card.textContent=passage
  const ids=new Set(Array.from(passage.matchAll(/\[(\d+)\]/g),m=>Number(m[1])))
  if(!ids.size)card.textContent+='\nUncited · review needed'
  for(const n of ids){
   const source=lines[n-1]?.trim()
   const p=document.createElement('p')
   p.textContent='['+n+'] '+(source||'Missing source')
   card.append(p)
  }
  $('dialog').append(card)
 }
 if(pendingSources.length&&pendingSources.every(n=>lines[n-1]?.trim())){
  button($('dialog'),'I reviewed the changed links',()=>{
   pendingSources=[]
   dialog.close()
   update()
  })
 }
}

$('media').onchange=async event=>{
 const control=event.target
 const file=control.files[0]
 control.value=''
 if(!file)return
 if(!file.size||file.size>25000000)return message('Select a nonempty recording up to 25 MB')
 if(!confirm('Confirm permission to transcribe this file locally. The transcript will be added to project sources.'))return
 const version=revision
 const status=$('mediaStatus')
 control.disabled=true
 status.textContent='Transcribing locally…'
 try{
  const response=await background('/transcribe',{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:file})
  const data=await response.json()
  if(version!==revision){
   status.textContent='Project changed. Check the task list for a separate result.'
   return
  }
  if(!response.ok){status.textContent=data.error;return}
  const lines=data.cues.map(c=>file.name.replace(/[|\r\n]/g,' ')+' · '+data.provider+' | '+c.start+' --> '+c.end+' | '+c.text)
  const ref=$('references')
  ref.value=[ref.value,...lines].filter(Boolean).join('\n')
  status.textContent=lines.length+' transcript segments added. Verify words and timings.'
  update()
 }catch{status.textContent='Transcription failed. Check the local server.'}
 finally{control.disabled=false}
}

$('memory').onclick=()=>{
 const index=db.clients.findIndex(c=>c.id===selected)
 if(index<0)return
 const client=db.clients[index]
 message(client.name,'Current project instructions stay separate from future client defaults. History checks run only on request and stay in this browser.')
 const note=document.createElement('textarea')
 note.placeholder='Feedback or revised guideline'
 $('dialog').append(note)
 function action(label,fn){
  const row=document.createElement('div')
  row.className='row'
  $('dialog').append(row)
  button(row,label,fn)
 }
 action('Save current writing and export defaults',()=>{
  const settings=preferences({...brief(),style:$('style').value,color:$('color').value})
  const summary=Object.entries(settings).map(([k,v])=>k+' · '+(v||'unset')).join('\n')
  if(!confirm('Use these settings for new '+client.name+' projects?\n'+summary))return
  db.clients[index]={...client,preferences:settings}
  persist()
  message('Saved future defaults',summary)
 })
 if(client.preferences)action('Clear writing and export defaults',()=>{
  db.clients[index]={...client,preferences:null}
  persist()
  dialog.close()
 })
 action('Apply to this project only',()=>{
  if(!note.value.trim())return note.focus()
  $('instructions').value=feedback(brief(),note.value).instructions
  update()
  dialog.close()
 })
 action('Save for future projects',()=>{
  if(!note.value.trim())return note.focus()
  db.clients[index]=feedback(client,note.value)
  persist()
  message('Updated future defaults',db.clients[index].instructions)
 })
 if(client.history?.length)action('Undo latest default change',()=>{
  db.clients[index]=undoFeedback(client)
  persist()
  message('Restored defaults',db.clients[index].instructions)
 })
 action('Compare meaning with a past project',()=>{
  const previous=priorProjects(db.projects,selected,id)
  message('Compare with a saved draft',previous.length?
   'Choose one draft for this client. Only the two texts go to the local comparison worker.':
   'No other saved drafts for this client.')
  previous.forEach(p=>action(p.topic,()=>{
   dialog.close()
   return comparePassages(p)
  }))
 })
 action('Check for repeated passages',()=>{
  const hits=repeated(db.projects,selected,id,body.value)
  message('Same-client history',hits.length?
   hits.map(x=>x.title+'\n“'+x.match+'”').join('\n\n'):
   'No matching eight-word passages in other saved projects for this client. This does not cover external sources.')
 })
}

$('similarity').onclick=()=>comparePassages()
async function comparePassages(prior){
 const version=revision
 const control=$('similarity')
 control.disabled=true
 control.lastChild.textContent='Comparing passages…'
 try{
  const references=prior?prior.body.split('\n').map(line=>/^(#|>) /.test(line)?'':line).join('\n'):$('references').value
  const response=await background('/api',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({action:'originality',brief:{body:body.value,references}})})
  const report=await response.json()
  if(!response.ok)return message('Originality review',report.error)
  if(version!==revision)return
  const scope=report.semantic?
   'Local MiniLM cosine similarity ≥ '+report.threshold+' and exact eight-word matches.':
   'Semantic model unavailable. Only exact eight-word matches checked.'
  message('Originality review',scope+'\n\n'+report.draftCount+' draft passages · '+report.sourceCount+
   ' source passages · '+report.total+' matches'+(report.total>20?' (top 20 shown)':'')+
   '\n'+(prior?'Compared only with “'+prior.topic+'”.':'Supplied sources only.')+
   ' Passages under five words, draft headings and editor notes are excluded. Similarity alone cannot establish plagiarism.')
  for(const hit of report.matches){
   const card=document.createElement('div')
   card.className='match'
   const title=document.createElement('strong')
   title.textContent=hit.exact?'Exact overlap':'Possible paraphrase · cosine '+hit.cosine
   card.append(title)
   const origin=prior?prior.topic+' · line '+hit.source:'Source ['+hit.source+']'
   for(const text of ['Draft line '+hit.line+' · '+hit.draft,origin+' · '+hit.original]){
    const p=document.createElement('p')
    p.textContent=text
    card.append(p)
   }
   if(hit.url){
    const link=document.createElement('a')
    link.href=hit.url
    link.target='_blank'
    link.rel='noopener noreferrer'
    link.textContent='Open source'
    card.append(link)
   }
   button(card,'Review draft line',()=>{
    dialog.close()
    view(false)
    const lines=body.value.split('\n')
    const start=lines.slice(0,hit.line-1).reduce((n,line)=>n+line.length+1,0)
    body.focus()
    body.setSelectionRange(start,start+lines[hit.line-1].length)
   })
   $('dialog').append(card)
  }
 }finally{
  control.disabled=false
  control.lastChild.textContent='Check originality'
 }
}

const recoveryRows=new Map()
const jobNames={extract:'Importing document',research:'Searching sources',write:'Writing with Azure',
 originality:'Comparing passages',transcribe:'Transcribing recording'}
async function controlJob(token,command){
 const response=await fetch('/control',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({token,command})})
 if(!response.ok)throw Error('Could not reach the job queue.')
 return response.json()
}
async function background(path,options){
 const panel=dialog.open?$('dialog'):$('tasks')
 const project=id, version=revision
 const ticket=await fetch(path==='/api'?'/jobs':path,options)
 if(!ticket.ok)return ticket
 const {token,kind}=await ticket.json()
 const record={kind,project,start:Date.now()}
 rememberJob(token,record)
 const row=document.createElement('div')
 const label=document.createElement('span')
 row.append(label)
 panel.append(row)
 const start=Date.now()
 let state='queued'
 function draw(){
  row.className='job '+state
  label.textContent=jobNames[kind]+' · '+state+' · '+Math.round((Date.now()-start)/1000)+'s'
 }
 draw()
 button(row,'Cancel',async e=>{
  const cancel=e.currentTarget
  cancel.disabled=true
  try{
   const status=await controlJob(token,'cancel')
   if(status.status==='cancelled'){
    state='cancelled'
    draw()
   }
  }catch{
   cancel.disabled=false
   cancel.textContent='Retry cancellation'
  }
 })
 try{
  for(;;){
   await new Promise(resolve=>setTimeout(resolve,450))
   if(!row.isConnected)$('tasks').append(row)
   const data=await controlJob(token,'status')
   state=data.status
   draw()
   if(['running','queued'].includes(state))continue
   if(state==='completed'&&((kind==='research'&&(!panel.contains(row)||!dialog.open))||
      (kind!=='research'&&version!==revision))){
    recoverJob(token,record)
    return Response.json({error:'Project changed. Review the separate job result.'},{status:409})
   }
   discardJob(token)
   if(state==='completed')return Response.json(data.result)
   return Response.json({error:data.error||'Job '+state+'. No changes applied.'},{status:409})
  }
 }catch(error){
  recoverJob(token,record)
  throw error
 }finally{row.remove()}
}

function savedJobs(){
 return JSON.parse(sessionStorage.getItem('forgeJobs')||'{}')
}
function rememberJob(token,record){
 const entries=savedJobs()
 if(record)entries[token]=record
 else delete entries[token]
 sessionStorage.setItem('forgeJobs',JSON.stringify(entries))
}
function discardJob(token){
 recoveryRows.get(token)?.remove()
 recoveryRows.delete(token)
 rememberJob(token,null)
 controlJob(token,'forget').catch(()=>{})
}
async function recoverJob(token,record){
 const row=document.createElement('div')
 recoveryRows.set(token,row)
 row.className='job'
 $('tasks').append(row)
 const project=db.projects.find(p=>p.id===record.project)
 const label=document.createElement('span')
 row.append(label)
 const title=(project?.topic||'Unassigned')+' · '+jobNames[record.kind]
 function dismiss(){
  discardJob(token)
  row.remove()
 }
 button(row,'Cancel & clear',dismiss)
 try{
  while(row.isConnected){
   if(!savedJobs()[token]){row.remove();return}
   const {status,result,error}=await controlJob(token,'status')
   if(!row.isConnected)return
   label.textContent=title+' · '+status
   if(status==='running'||status==='queued'){
    await new Promise(resolve=>setTimeout(resolve,1000))
    continue
   }
   row.replaceChildren(label)
   if(status==='completed'){
    button(row,'Download result',()=>{
     const link=document.createElement('a')
     link.download=record.kind+'-result.json'
     link.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}))
     link.click()
     setTimeout(()=>URL.revokeObjectURL(link.href),30000)
    })
   }else{
    label.textContent+=' · '+(error||'No result available. Run again if needed.')
   }
   button(row,'Clear',dismiss)
   return
  }
 }catch{
  label.textContent=title+' · Connection lost'
  button(row,'Reconnect',()=>{row.remove();recoverJob(token,record)})
 }
}
for(const [token,record] of Object.entries(savedJobs()))recoverJob(token,record)


async function backupKey(secret,salt){
 const bytes=new TextEncoder().encode(secret)
 const key=await crypto.subtle.importKey('raw',bytes,'PBKDF2',false,['deriveKey'])
 return crypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:600000,hash:'SHA-256'},
  key,{name:'AES-GCM',length:256},false,['encrypt','decrypt'])
}
async function packBackup(workspace,secret){
 const salt=crypto.getRandomValues(new Uint8Array(16))
 const iv=crypto.getRandomValues(new Uint8Array(12))
 const data=new TextEncoder().encode(JSON.stringify(workspace))
 const encrypted=await crypto.subtle.encrypt({name:'AES-GCM',iv},await backupKey(secret,salt),data)
 return new Blob(['CFB1',salt,iv,encrypted],{type:'application/octet-stream'})
}
async function unpackBackup(file,secret){
 if(file.size>20000000||file.size<48)throw Error()
 const bytes=new Uint8Array(await file.arrayBuffer())
 const decoder=new TextDecoder()
 if(decoder.decode(bytes.slice(0,4))!=='CFB1')throw Error()
 const decoded=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes.slice(20,32)},
  await backupKey(secret,bytes.slice(4,20)),bytes.slice(32))
 const data=JSON.parse(decoder.decode(decoded))
 for(const group of [data.clients,data.projects]){
  if(!Array.isArray(group)||new Set(group.map(x=>x.id)).size!==group.length||
    group.some(x=>!x.id||typeof x.id!=='string'))throw Error()
 }
 for(const c of data.clients){
  if([c.name,c.audience,c.instructions,...(c.history||[])].some(s=>typeof s!=='string'))throw Error()
 }
 for(const p of data.projects){
  if(fields.some(k=>typeof p[k]!=='string')||!Array.isArray(p.pendingSources||[])||
     (p.client&&!data.clients.some(c=>c.id===p.client)))throw Error()
 }
 return data
}
function mergeBackup(incoming){
 const ids=new Map()
 const clients=incoming.clients.map(c=>{
  const copy=db.clients.some(x=>x.id===c.id)
  const next=copy?crypto.randomUUID():c.id
  ids.set(c.id,next)
  return {...c,id:next,name:c.name+(copy?' (restored)':'')}
 })
 const projects=incoming.projects.map(p=>{
  const copy=db.projects.some(x=>x.id===p.id)
  return {...p,id:copy?crypto.randomUUID():p.id,client:ids.get(p.client)||'',
   topic:p.topic+(copy?' (restored)':''),provider:'Local'}
 })
 return {projects:[...db.projects,...projects],clients:[...db.clients,...clients]}
}
function backupPanel(){
 message('Backup & restore','Includes all saved projects, source text, clients and feedback in this browser. Unsaved edits, recordings, keys and jobs are excluded. Keep your passphrase safe. It cannot be recovered.')
 const panel=$('dialog')
 const pass=document.createElement('input')
 pass.type='password'
 pass.autocomplete='new-password'
 pass.placeholder='Passphrase · at least 12 characters'
 const file=document.createElement('input')
 file.type='file'
 file.accept='.forgebackup'
 const status=document.createElement('p')
 status.setAttribute('role','status')
 panel.append(pass,status)
 let busy=false
 function action(label,execute){
  const row=document.createElement('div')
  row.className='row'
  panel.append(row)
  button(row,label,async()=>{
   if(busy)return
   if(pass.value.length<12){status.textContent='Enter at least 12 characters.';return}
   busy=true
   status.textContent='Working locally…'
   try{await execute(pass.value)}
   catch(e){status.textContent=e.name==='QuotaExceededError'?'Storage full. Existing projects are unchanged.':'Check your passphrase and backup file. No projects were changed.'}
   finally{busy=false}
  })
 }
 action('Download encrypted backup',async secret=>{
  const blob=await packBackup(db,secret)
  if(!dialog.open||!pass.isConnected)return
  const link=document.createElement('a')
  link.href=URL.createObjectURL(blob)
  link.download='ContentForge-'+new Date().toISOString().slice(0,10)+'.forgebackup'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),30000)
  status.textContent='Download started. Verify the backup before clearing this browser.'
  pass.value=''
 })
 panel.append(file)
 action('Restore as copies',async secret=>{
  if(!file.files.length){status.textContent='Choose a backup file.';return}
  const incoming=await unpackBackup(file.files[0],secret)
  if(!dialog.open||!pass.isConnected)return
  if(!confirm('Add '+incoming.projects.length+' saved projects and '+incoming.clients.length+' clients? Existing records will remain unchanged.')){
   status.textContent='Restore cancelled.'
   return
  }
  const merged=mergeBackup(incoming)
  localStorage.setItem('forge1',JSON.stringify(merged))
  db=merged
  options(selected)
  recent()
  pass.value=''
  status.textContent='Restored. Open Projects to review the imported copies.'
 })
 dialog.addEventListener('close',()=>{pass.value=''},{once:true})
}


async function clientFile(action){
 const response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})})
 if(!response.ok)return null
 return action==='clientBrief'?response.json():response.blob()
}
const progress=document.createElement('div')
progress.id='progress'
$('paper').before(progress)
$('paper').addEventListener('scroll',()=>{
 const paper=$('paper')
 progress.style.setProperty('--position',100*paper.scrollTop/Math.max(1,paper.scrollHeight-paper.clientHeight)+'%')
})

function renderHome(){
 const list=$('assignments')
 list.replaceChildren()
 if(!db.projects.length){
  button(list,'Create your first project',()=>openProject())
 }
 for(const project of db.projects.filter(p=>!p.sample)){
  const card=document.createElement('section')
  const client=db.clients.find(c=>c.id===project.client)
  const label=document.createElement('small')
  label.textContent=[client?.name||'Independent',project.mode,project.length?project.length+' words':''].filter(Boolean).join('   /   ')
  const title=document.createElement('h2')
  title.textContent=project.topic
  card.append(label,title)
  button(card,project.body?'Open draft →':'Open brief →',()=>openProject(project))
  if(client)button(card,'Client instructions',()=>message(client.name,client.instructions))
  if(project.id==='first-assignment'&&currentBrief?.clips)button(card,'Clip timings',showClips)
  list.append(card)
 }
}
function showClips(){
 message('Editor cues','Source ranges are separate from the estimated narration clock. Check rights and final cuts before publishing.')
 for(const clip of currentBrief.clips){
  const a=document.createElement('a')
  a.className='row'
  a.textContent=clip.label
  a.href=clip.url
  a.target='_blank'
  a.rel='noopener noreferrer'
  $('dialog').append(a)
 }
}
function showHome(){
 if($('status').textContent==='Unsaved'&&!confirm('Leave without saving?'))return
 openProject({},true)
 document.body.classList.add('landing')
 history.replaceState(null,'',location.pathname)
 renderHome()
}
async function initialize(){
 const direct=location.hash==='#client'
 options('')
 recent()
 const project=await clientFile('clientBrief')
 if(!project)return
 currentBrief=project
 const client='studio-first'
 const key='seed-local-brief-v2'
 if(!localStorage.getItem(key)){
  const c=db.clients.find(c=>c.id===client)
  const profile={id:client,name:project.clientName,audience:project.audience,instructions:project.instructions,
   preferences:{mode:project.mode,length:project.length,tone:project.tone,banned:project.banned}}
  if(!c)db.clients.push(profile)
  else if(c.instructions.startsWith('Educational YouTube narration.'))Object.assign(c,profile)
  if(!db.projects.some(p=>p.id==='first-assignment')){
   const {clips,exercises,clientName,...draft}=project
   db.projects.unshift({...draft,id:'first-assignment',client})
  }
  persist()
  localStorage.setItem(key,'1')
 }
 options($('client').value)
 recent()
 if(direct&&document.body.classList.contains('landing')){
  const task=db.projects.find(p=>p.id==='first-assignment')
  if(task){openProject(task);view(true)}
 }
}
initialize()
