const assert=require('node:assert/strict')
const {changedCitations}=require('./source_review')
const text='Claim [1]. Another [2]. Repeated [2].'
const a='first\nsecond'
const b='second\nfirst'
assert.deepEqual(changedCitations(text,a,b),[1,2])
assert.deepEqual(changedCitations(text,a,a+'\nthird'),[])
assert.deepEqual(changedCitations(text,b,b,[1,2]),[1,2])
assert.deepEqual(changedCitations('Only [2]',a,a,[1,2]),[2])
assert.deepEqual(changedCitations(text,a,'first'),[2])
assert.deepEqual(changedCitations('Bad [0] [99]',a,a),[0,99])
