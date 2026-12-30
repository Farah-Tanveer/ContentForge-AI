function citationsIn(text){
 return new Set(Array.from(text.matchAll(/\[(\d+)\]/g),m=>Number(m[1])))
}

function changedCitations(text, before, after, pending=[]){
 const oldLines=before.split('\n')
 const lines=after.split('\n')
 const flagged=new Set(pending)
 return Array.from(citationsIn(text)).filter(n=>{
  const current=lines[n-1]?.trim()
  return !current||oldLines[n-1]?.trim()!==current||flagged.has(n)
 })
}

if(typeof module!=='undefined')module.exports={changedCitations}
