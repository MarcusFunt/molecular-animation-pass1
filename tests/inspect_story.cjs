const fs=require('fs'),path=require('path'),z=require('zlib');
const root=require('path').resolve(__dirname, '..');
const base=root+'/repositories/mol-view-stories';
const {decodeMsgPack}=require(base+'/node_modules/molstar/lib/commonjs/mol-io/common/msgpack/decode.js');
const d=decodeMsgPack(new Uint8Array(z.inflateSync(fs.readFileSync(base+'/@mol-view-stories/webapp/public/examples/simple/story.mvstory'))));
console.log(JSON.stringify({version:d.version,metadata:d.story.metadata,javascript:d.story.javascript.slice(0,1000),scenes:d.story.scenes.map(s=>({id:s.id,key:s.key,header:s.header,description:s.description.slice(0,100),javascript:s.javascript.slice(0,500),camera:s.camera})),assets:d.story.assets.length},null,2));
