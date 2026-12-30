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

function repeated(projects,client,id,text){
 if(!client)return []
 const current=wordGroups(text)
 const hits=[]
 for(const p of projects){
  if(p.client!==client||p.id===id)continue
  const match=Array.from(wordGroups(p.body)).find(group=>current.has(group))
  if(match)hits.push({title:p.topic,match})
 }
 return hits
}
if(typeof module!=='undefined')module.exports={feedback,undoFeedback,repeated}
