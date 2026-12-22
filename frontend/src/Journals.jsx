import React,{useEffect,useState} from 'react';

export default function Journals({api}){
  const [items,setItems]=useState([]), [index,setIndex]=useState(0);
  const [result,setResult]=useState(null), [error,setError]=useState('');
  const [busy,setBusy]=useState(false), [retry,setRetry]=useState(0);
  useEffect(()=>{
    let active=true;
    setError('');
    fetch(api+'/api/journals').then(r=>{if(!r.ok)throw Error();return r.json()})
      .then(d=>{if(active)setItems(d)})
      .catch(()=>{if(active)setError('Could not load the journal examples.')});
    return ()=>{active=false};
  },[api,retry]);
  async function run(){
    setBusy(true);setError('');setResult(null);
    try{
      const r=await fetch(api+'/api/journals/'+items[index].id);
      if(!r.ok)throw Error();
      setResult(await r.json());
    }catch{setError('Journal models unavailable. Try again later.')}
    finally{setBusy(false)}
  }
  return <>
    <section>
      <h2>Fictional journal</h2>
      {items.length>0 ? <>
        <label>Example<select value={index} disabled={busy} onChange={e=>{setIndex(Number(e.target.value));setResult(null);setError('')}}>
          {items.map((item,i)=><option key={item.id} value={i}>{i+1} · {item.text.slice(0,47)}…</option>)}
        </select></label>
        <p>{items[index].text}</p>
        <button onClick={run} disabled={busy}>{busy?'Running…':'Compare models'}</button>
      </> : error?<button onClick={()=>setRetry(retry+1)}>Retry</button>:<p>Loading examples…</p>}
      {error&&<p role="alert">{error}</p>}
    </section>
    {result&&<div aria-live="polite">{Object.entries(result.models).map(([name,rows])=>
      <section key={name}><h2>{name}</h2><div className="tablewrap"><table><thead><tr>
        <th>Concept</th><th>Score</th><th>Threshold</th><th>Prediction</th><th>Source label</th>
      </tr></thead><tbody>{rows.map((r,i)=><tr key={r.name}><th>{r.name}</th><td>{r.score.toFixed(4)}</td>
        <td>{r.threshold.toFixed(4)}</td><td>{r.detected?'Present':'Absent'}</td><td>{result.labels[i]?'Present':'Absent'}</td></tr>)}</tbody></table></div></section>)}</div>}
    <section><h2>How to read the results</h2><p>The server runs both trained output layers on features prepared offline for seven synthetic English journals. Scores describe text patterns. Low mood does not establish depression. No patient data or clinical predictions are supported.</p>
      <small>Selected from <a href="https://huggingface.co/datasets/CHI-TUM/mentalkg">CHI-TUM MentalKG</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Three source labels retained.</small></section>
  </>
}
