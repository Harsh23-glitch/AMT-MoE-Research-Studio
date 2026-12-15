import React,{useState} from 'react';
const api=import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? 'http://localhost:8000' : '');
export default function Account(){
 const [username,U]=useState(''),[password,P]=useState(''),[token,T]=useState(''),[user,M]=useState(null),[error,E]=useState(''),[items,I]=useState([]),[title,S]=useState('');
 async function request(path,options={},access=token){
 const r=await fetch(api+path,{...options,headers:{'Content-Type':'application/json',...(access?{Authorization:'Bearer '+access}:{})}});
 if(!r.ok)throw Error('Request failed ('+r.status+')');return r.json();
 }
 async function login(e){e.preventDefault();E('');try{const data=await request('/api/auth/login',{method:'POST',body:JSON.stringify({username,password})},'');const profile=await request('/api/auth/me',{},data.access_token);T(data.access_token);M(profile)}catch(e){E(e.message)}finally{P('')}}
 async function refresh(){try{E('');I(await request('/api/experiments'))}catch(e){E(e.message)}}
 async function create(e){e.preventDefault();try{E('');await request('/api/experiments',{method:'POST',body:JSON.stringify({title})});S('');await refresh()}catch(e){E(e.message)}}
 return <section><h2>Research account</h2>{!user?<form onSubmit={login}><label>Username<input autoComplete="username" required value={username} onChange={e=>U(e.target.value)}/></label><label>Password<input type="password" autoComplete="current-password" required value={password} onChange={e=>P(e.target.value)}/></label><button>Sign in</button></form>:<><p>{user.username} · {user.role}</p><button onClick={()=>{T('');M(null);I([]);E('');S('')}}>Sign out</button>{['researcher','administrator'].includes(user.role)&&<><h2>Experiment metadata</h2><form onSubmit={create}><label>Non-sensitive experiment title<input required maxLength={120} value={title} onChange={e=>S(e.target.value)}/></label><button>Create experiment</button></form><button onClick={refresh}>Refresh experiments</button><ul>{items.map(x=><li key={x.id}>{x.title}</li>)}</ul></>}</>}{error&&<p role="alert">{error}</p>}<p>Use demonstration accounts and non-sensitive metadata only.</p></section>
}
