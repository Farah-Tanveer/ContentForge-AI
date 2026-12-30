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
function clipLink(value,start){
 if(!value.trim())return ''
 const url=new URL(value)
 if(url.protocol!=='https:'||url.username||url.password||url.port)throw Error('Use an HTTPS YouTube video link.')
 let id
 if(url.hostname==='youtu.be')id=url.pathname.slice(1)
 if(['youtube.com','www.youtube.com','m.youtube.com'].includes(url.hostname)){
  if(url.pathname==='/watch')id=url.searchParams.get('v')
  else id=url.pathname.match(/^\/(?:shorts|embed)\/([^/]+)$/)?.[1]
 }
 if(!id||!/^[\w-]{11}$/.test(id))throw Error('Enter a valid YouTube watch, short or share link.')
 const time=Math.floor(seconds(start))
 if(!Number.isSafeInteger(time)||time<0)throw Error('Invalid time')
 return 'https://www.youtube.com/watch?v='+id+'&t='+time+'s'
}
if(typeof module!=='undefined')module.exports={captions,clipLink}
