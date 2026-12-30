const assert=require('node:assert/strict')
const {feedback,undoFeedback,repeated}=require('./memory')
const profile={instructions:'Keep sentences short.'}
const revised=feedback(profile,'Use British English.')
assert.equal(undoFeedback(revised).instructions,profile.instructions)
assert.equal(revised.instructions,'Keep sentences short.\nUse British English.')
const body='This is an example of a distinctive repeated passage.'
const projects=['a','b','a',''].map((client,id)=>({id,body,client,topic:'Project '+id}))
assert.deepEqual(repeated(projects,'a',0,body).map(x=>x.title),['Project 2'])
assert.deepEqual(repeated(projects,'',0,body),[])
assert.deepEqual(repeated(projects,'b',0,'> '+body),[])
assert.deepEqual(repeated(projects,'a',0,'short passage'),[])
