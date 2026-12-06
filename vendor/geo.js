const fs=require('fs');const tc=require('topojson-client');
const s=JSON.parse(fs.readFileSync('node_modules/us-atlas/states-10m.json'));
const feats=tc.feature(s,s.objects.states).features;
const r=x=>JSON.parse(JSON.stringify(x,(k,v)=>typeof v==='number'?Math.round(v*1000)/1000:v));
const fl=feats.find(f=>f.id==='12');
fs.writeFileSync('../data/fl_outline.json',JSON.stringify(r({type:'Feature',properties:{name:'Florida'},geometry:fl.geometry})));
console.log('ok');
