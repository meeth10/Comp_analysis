import {createServer} from 'node:http';
import {readFileSync, existsSync} from 'node:fs';
import {join, extname} from 'node:path';
const types={'.html':'text/html','.js':'text/javascript','.css':'text/css'};
createServer((req,res)=>{let p=req.url==='/'?'index.html':req.url.slice(1); let file=join(process.cwd(),p); if(!existsSync(file)){res.writeHead(404); return res.end('not found')} res.setHeader('Content-Type',types[extname(file)]||'text/plain'); res.end(readFileSync(file));}).listen(5173,'127.0.0.1',()=>console.log('Frontend http://127.0.0.1:5173'));
