// Match only explicit caption intervals. Never infer a duration from nearby text.
function seconds(stamp){
 return stamp.replace(',','.').split(':').reduce((total,n)=>total*60+Number(n),0)
}
function captions(text){
 const cues=[]
 const pattern=/^(?:(?:\d{2,}):)?[0-5]\d:[0-5]\d[.,]\d{3}$/
 for(const block of text.trim().split(/\r?\n\s*\r?\n/)){
  const lines=block.split(/\r?\n/)
  const index=lines.findIndex(line=>line.includes('-->'))
  if(index<0)continue
  const [start,end]=lines[index].trim().split(/\s+-->\s+|\s+/)
  const quote=lines.slice(index+1).join(' ').replace(/<[^>]*>/g,'').trim()
  if(pattern.test(start)&&pattern.test(end)&&seconds(end)>seconds(start)&&quote)
   cues.push({start,end,quote})
 }
 return cues
}
if(typeof module!=='undefined')module.exports={captions}
