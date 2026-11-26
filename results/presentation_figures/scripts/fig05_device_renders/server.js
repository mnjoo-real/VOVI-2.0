const http=require('http'),fs=require('fs'),path=require('path');
const root=__dirname;
const types={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.png':'image/png','.3mf':'application/octet-stream'};
http.createServer((req,res)=>{
  if(req.method==='POST'&&req.url.startsWith('/save/')){
    const name=path.basename(req.url.slice(6));let b=[];req.on('data',c=>b.push(c));req.on('end',()=>{
      const s=Buffer.concat(b).toString();const d=s.replace(/^data:image\/png;base64,/,'');
      fs.writeFileSync(path.join(root,'out',name),Buffer.from(d,'base64'));res.end('ok '+name);});return;}
  let p=path.join(root,decodeURIComponent(req.url.split('?')[0]));if(p.endsWith('/'))p+='index.html';
  fs.readFile(p,(e,d)=>{if(e){res.statusCode=404;return res.end('nf');}res.setHeader('Content-Type',types[path.extname(p)]||'application/octet-stream');res.end(d);});
}).listen(8765,()=>console.log('listening 8765'));
