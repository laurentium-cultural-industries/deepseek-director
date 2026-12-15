const fs=require('fs'), src=fs.readFileSync(require('path').join(__dirname,'Loom.html'),'utf8')
let safe=Infinity,bad=0,first
const f=src.slice(src.indexOf('const {cos:'),src.indexOf('let pos=0')).replace(/if\(!i\|\|i%span\)[\s\S]*?const steel=/,'const room=Math.min(points[n],points[n+1],w-points[n],h-points[n+1]);if(room<2){if(!bad)first=frame;bad++}safe=Math.min(room,safe)}}}\nconst steel=')
new Function('const c={width:568,height:568},ctx={clearRect(){}};let safe=Infinity,bad=0,first;'+f+';for(let j=0;j<240;j++)draw(j);console.log({bad,safe,first});if(bad)throw Error("overflow")')()
