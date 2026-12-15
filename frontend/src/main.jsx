import React,{useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
const pages=['Overview','Screening','Consultations','Temporal analysis','Evaluation','Resources','Data governance'];
const api=import.meta.env.VITE_API_URL||'http://localhost:8000';
function App(){
const [page,setPage]=useState('Overview'),[status,setStatus]=useState('Not checked'),[evaluation,setEvaluation]=useState('Not checked');
async function check(path,set){try{const r=await fetch(api+path);if(!r.ok)throw Error();set((await r.json()).status)}catch{set('Unavailable')}}
return <div className="shell"><aside><h2>Research Studio</h2><small>RESEARCH WORKSPACE</small><nav aria-label="Workspace">{pages.map(p=><button key={p} aria-current={page===p?'page':undefined} className={page===p?'active':''} onClick={()=>setPage(p)}>{p}</button>)}</nav></aside><main><header>Research prototype · Demonstration only</header><h1>{page}</h1>{page==='Overview'?<><section><h2>System status</h2><p aria-live="polite">Backend: {status}</p><button onClick={()=>check('/health',setStatus)}>Check connection</button></section><section><h2>Research workspace</h2><p>Clinical inference is disabled. Explore the modules using the navigation.</p></section></>:page==='Evaluation'?<section><h2>Evaluation status</h2><p aria-live="polite">{evaluation}</p><button onClick={()=>check('/api/evaluation',setEvaluation)}>Refresh status</button><p>No experimental results are available.</p></section>:<section><h2>{page} workspace</h2><p>This module is pending implementation. Do not enter personal or clinical information.</p></section>}</main></div>}
createRoot(document.getElementById('root')).render(<App/>);