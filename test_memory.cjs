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

const {assignment,preferences}=require('./memory')
const a={id:'a',preferences:preferences({length:'300',banned:'Alpha',references:'Private',body:'Private',provider:'Azure'})}
const b={id:'b',preferences:{length:'500',banned:'Beta'}}
assert.deepEqual(a.preferences,{length:'300',banned:'Alpha'})
assert.equal(assignment(a,{length:'200'}).length,'200')
assert.equal(assignment(a).length,'300')
assert.equal(assignment(b).banned,'Beta')
assert.deepEqual(assignment(null),{})
const {priorProjects}=require('./memory')
assert.deepEqual(priorProjects(projects,'a',2).map(p=>p.id),[0])
assert.deepEqual(priorProjects(projects,'',0),[])
assert.deepEqual(priorProjects(projects,'b',1),[])
