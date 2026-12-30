function feedback(profile, note){
 const history=[...(profile.history||[]),profile.instructions||'']
 return {...profile,history,instructions:[profile.instructions,note.trim()].filter(Boolean).join('\n')}
}

function undoFeedback(profile){
 if(!profile.history?.length)return profile
 return {...profile,instructions:profile.history.at(-1),history:profile.history.slice(0,-1)}
}

function wordGroups(value){
 const words=value.replace(/^(?:>|#) .*$/gm,'').toLowerCase().match(/[\p{L}\p{N}’']+/gu)||[]
 return new Set(words.slice(7).map((_,i)=>words.slice(i,i+8).join(' ')))
}

function priorProjects(projects,client,id){
 return client?projects.filter(p=>p.client===client&&p.id!==id):[]
}

function repeated(projects,client,id,text){
 if(!client)return []
 const current=wordGroups(text)
 const hits=[]
 for(const p of priorProjects(projects,client,id)){
  const match=Array.from(wordGroups(p.body)).find(group=>current.has(group))
  if(match)hits.push({title:p.topic,match})
 }
 return hits
}
function preferences(project){
 const allowed=['length','mode','tone','required','banned','style','color']
 return Object.fromEntries(allowed.filter(k=>typeof project[k]==='string').map(k=>[k,project[k]]))
}

function assignment(profile,overrides={}){
 if(!profile)return {...overrides}
 return {...preferences(profile.preferences||{}),audience:profile.audience,
  instructions:profile.instructions,...overrides,client:profile.id}
}
if(typeof module!=='undefined')module.exports={feedback,undoFeedback,repeated,preferences,assignment,priorProjects}
