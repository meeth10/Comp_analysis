import React, {useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';

type Row={metric:string;value:number;currency?:string;unit?:string;source_type:string;formula?:string;confidence:number;source?:{document_name:string;page_number:number;source_text:string}};
function App(){
 const [status,setStatus]=useState<string[]>([]); const [rows,setRows]=useState<Row[]>([]); const [inference,setInference]=useState('');
 async function upload(file:File){const fd=new FormData(); fd.append('file',file); const r=await fetch('http://localhost:8000/documents/upload',{method:'POST',body:fd}); const data=await r.json(); setStatus(data.status||[]); setInference(data.inference||''); const fr=await fetch('http://localhost:8000/companies/1/financials'); setRows(await fr.json());}
 return <div className="shell"><aside><h2>Finance Comps</h2>{['Overview','Companies','Comparisons','Documents','Settings'].map(x=><div className="nav" key={x}>{x}</div>)}</aside><main><h1>Company Analysis</h1><label className="drop">Drop / select PDF<input type="file" accept="application/pdf" onChange={e=>e.target.files&&upload(e.target.files[0])}/></label><section className="status">{status.map(s=><span key={s}>✓ {s}</span>)}</section><table><thead><tr><th>Metric</th><th>Value</th><th>Basis</th><th>Source</th></tr></thead><tbody>{rows.map(r=><tr key={r.metric+r.source_type}><td>{r.metric}</td><td>{r.value.toLocaleString()} {r.currency||''}</td><td>{r.source_type}{r.formula?' · '+r.formula:''}</td><td>{r.source?`${r.source.document_name} p.${r.source.page_number}`:'calculated'}</td></tr>)}</tbody></table><div className="card"><b>Inference</b><p>{inference||'Upload a financial PDF to generate the first analytical inference.'}</p></div></main></div>
}
createRoot(document.getElementById('root')!).render(<App/>);
