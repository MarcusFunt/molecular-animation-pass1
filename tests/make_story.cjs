const fs=require('fs'),z=require('zlib'),crypto=require('crypto');
const P=require('path').resolve(__dirname, '..'),B=P+'/repositories/mol-view-stories';
const {encodeMsgPack}=require(B+'/node_modules/molstar/lib/commonjs/mol-io/common/msgpack/encode.js');
const {decodeMsgPack}=require(B+'/node_modules/molstar/lib/commonjs/mol-io/common/msgpack/decode.js');
const xyz=fs.readFileSync(P+'/assets/1UBQ.pdb','utf8').split(/\r?\n/).filter(s=>s.startsWith('ATOM')).map(s=>[+s.slice(30,38),+s.slice(38,46),+s.slice(46,54)]);
const c=[0,1,2].map(i=>xyz.reduce((a,x)=>a+x[i],0)/xyz.length);
const js=color=>`const structure = builder.download({url:'http://127.0.0.1:3036/1UBQ.pdb'}).parse({format:'pdb'}).modelStructure({});
structure.component({selector:'polymer'}).representation({type:'cartoon'}).color({color:'${color}'});
structure.component({selector:'polymer'}).label({text:'Ubiquitin'});`;
const scenes=[0,1].map((i)=>({id:crypto.randomUUID(),key:'scene_'+i,header:i?'Ubiquitin close view':'Ubiquitin overview',
 description:i?'A closer view of the same deposited structure.':'Experimental structure 1UBQ, cartoon representation.',
 javascript:js(i?'cyan':'orange'),camera:{mode:'perspective',target:c,position:[c[0]+(i?16:30),c[1]+(i?12:24),c[2]+(i?22:48)],up:[0,1,0],fov:0.7854},linger_duration_ms:2000,transition_duration_ms:1000}));
const data={version:1,story:{metadata:{title:'Pass 1 ubiquitin story',author_note:'Independent two-view test'},javascript:'',scenes,assets:[]}};
const encoded=encodeMsgPack(data),bytes=z.deflateSync(encoded,{level:3});
fs.writeFileSync(P+'/assets/pass1-ubiquitin.mvstory',bytes);
const decoded=decodeMsgPack(new Uint8Array(z.inflateSync(bytes)));
if(decoded.story.scenes.length!==2)throw Error('round trip failed');
console.log('PASS',decoded.story.metadata.title,decoded.story.scenes.length,'camera targets',c);
