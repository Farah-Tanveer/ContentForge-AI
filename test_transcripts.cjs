const assert=require('node:assert/strict')
const {captions}=require('./transcripts')
assert.deepEqual(captions('1\r\n00:00:02,010 --> 00:00:03,200\r\nA wave\r\nbreaks.'),[
 {start:'00:00:02,010',end:'00:00:03,200',quote:'A wave breaks.'}
])
assert.equal(captions('WEBVTT\n\n00:02.000 --> 00:04.000 align:start\n<b>Ocean</b>')[0].quote,'Ocean')
assert.deepEqual(captions('00:03.000 --> 00:02.000\nReversed\n\n00:22 No end'),[])

const {clipLink}=require('./transcripts')
for(const url of ['https://youtu.be/abcdefgh123?share=abc','https://www.youtube.com/watch?v=abcdefgh123&t=500s','https://youtube.com/shorts/abcdefgh123']){
 assert.equal(clipLink(url,'01:03.235'),'https://www.youtube.com/watch?v=abcdefgh123&t=63s')
}
assert.throws(()=>clipLink('https://youtube.com.example.org/watch?v=abcdefgh123','00:01.000'))
assert.equal(clipLink('','00:01.000'),'')
