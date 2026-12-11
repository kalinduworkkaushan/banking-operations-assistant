import { useEffect, useMemo, useState } from 'react'
import { Activity, AlertTriangle, ArrowDownLeft, ArrowUpRight, Bell, ChevronDown, CircleHelp, Clock3, CreditCard, LayoutDashboard, Search, Send, ShieldCheck, Users, WalletCards, Zap } from 'lucide-react'

const API = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
type RequestItem = { id:string; text:string; category:string; priority:string; status:string; confidence?:number; humanReview:boolean; createdAt:string }
const samples: RequestItem[] = [
 {id:'REQ-10482',text:'I noticed an unauthorized transaction on my account.',category:'Fraud concern',priority:'Critical',status:'Needs review',confidence:0.96,humanReview:true,createdAt:'Just now'},
 {id:'REQ-10481',text:'My debit card was retained by the ATM.',category:'Card issue',priority:'High',status:'In progress',confidence:0.91,humanReview:true,createdAt:'8 min ago'},
 {id:'REQ-10480',text:'Please explain the monthly service fee on my account.',category:'Account access/info',priority:'Normal',status:'Open',confidence:0.94,humanReview:false,createdAt:'21 min ago'},
 {id:'REQ-10479',text:'My transfer has not reached the recipient.',category:'Payment/transfer',priority:'High',status:'Open',confidence:0.89,humanReview:true,createdAt:'36 min ago'},
 {id:'REQ-10478',text:'I need to update my mailing address.',category:'Account access/info',priority:'Low',status:'Resolved',confidence:0.97,humanReview:false,createdAt:'1 hr ago'},
]
function pick(o:any, keys:string[], fallback:any='—') { for (const k of keys) if (o?.[k] !== undefined && o?.[k] !== null) return o[k]; return fallback }
function App() {
 const [items,setItems] = useState<RequestItem[]>(samples)
 const [text,setText] = useState('')
 const [loading,setLoading] = useState(false)
 const [error,setError] = useState('')
 const [notice,setNotice] = useState('')
 const [online,setOnline] = useState(false)
 const [query,setQuery] = useState('')
 const [filter,setFilter] = useState('All requests')
 const [lastResult,setLastResult] = useState<any>(null)
 useEffect(()=>{ fetch(`${API}/api/health`).then(r=>setOnline(r.ok)).catch(()=>setOnline(false)) },[])
 const visible = useMemo(()=>items.filter(x=>(filter==='All requests'||(filter==='Needs review'?x.humanReview:x.priority===filter)) && `${x.id} ${x.text} ${x.category}`.toLowerCase().includes(query.toLowerCase())),[items,filter,query])
 const high = items.filter(x=>['High','Critical'].includes(x.priority)).length
 const review = items.filter(x=>x.humanReview).length
 async function submit(e:React.FormEvent) {
  e.preventDefault(); if(!text.trim()) return
  setLoading(true);setError('');setNotice('');setLastResult(null)
  try {
   const res=await fetch(`${API}/api/requests`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({request_text:text.trim()})})
   const data=await res.json().catch(()=>({}))
   if(!res.ok) throw new Error(data.detail||`API returned ${res.status}`)
   setLastResult(data)
   const nested=data.request||data.result||data
   const id=String(pick(nested,['request_id','id','ticket_id'],'REQ-'+Math.random().toString(36).slice(2,10).toUpperCase()))
   const category=String(pick(nested,['category','predicted_category','predicted_label','label'],'Classified — inspect API response'))
   const priority=String(pick(nested,['priority','predicted_priority'],'Normal'))
   const needs=Boolean(pick(nested,['human_review_required','requires_human_review','human_review'],true))
   const confidence=Number(pick(nested,['confidence','prediction_confidence'],NaN))
   setItems(prev=>[{id,text:text.trim(),category,priority,status:needs?'Needs review':'Open',confidence:Number.isFinite(confidence)?confidence:undefined,humanReview:needs,createdAt:'Just now'},...prev])
   setNotice('Request submitted successfully to the API.');setText('')
  } catch(err:any) {setError(`${err.message}. Confirm the FastAPI server is running and CORS allows http://localhost:5173.`)}
  finally {setLoading(false)}
 }
 return <div className="shell">
  <aside className="sidebar"><div className="brand"><div className="brandmark"><WalletCards size={22}/></div><div><b>BankOps</b><small>OPERATIONS INTELLIGENCE</small></div></div>
   <div className="navlabel">WORKSPACE</div><a className="nav active"><LayoutDashboard size={18}/> Overview</a><a className="nav" href="#requests"><Activity size={18}/> Request queue <span className="navcount">{items.length}</span></a><a className="nav" href="#submit"><Send size={18}/> New request</a>
   <div className="navlabel">MANAGEMENT</div><a className="nav"><Users size={18}/> Customers</a><a className="nav"><ShieldCheck size={18}/> Risk & compliance</a><a className="nav"><CreditCard size={18}/> Cards & payments</a>
   <div className="sidebar-bottom"><div className="secure"><ShieldCheck size={17}/><div><b>Controlled environment</b><small>Human review enabled</small></div></div><div className="profile"><div className="avatar">BO</div><div><b>Operations team</b><small>Administrator</small></div><ChevronDown size={15}/></div></div>
  </aside>
  <main className="main"><header className="topbar"><div className="crumb">Workspace <span>/</span> Overview</div><div className="top-actions"><div className={`connection ${online?'good':'bad'}`}><i/>{online?'API connected':'API disconnected'}</div><button className="iconbtn" aria-label="Notifications"><Bell size={18}/><em/></button><div className="date">Friday, 11 December 2026</div></div></header>
   <section className="content"><div className="welcome"><div><div className="eyebrow">OPERATIONS OVERVIEW</div><h1>Good afternoon</h1><p>Monitor incoming banking requests and review priority cases.</p></div></div>
    <div className="metrics">
     <Metric icon={<Activity/>} label="Total requests" value={items.length.toLocaleString()} foot="Requests in this workspace" tone="blue"/>
     <Metric icon={<AlertTriangle/>} label="High priority" value={String(high)} foot="Require faster attention" tone="orange"/>
     <Metric icon={<ShieldCheck/>} label="Human review" value={String(review)} foot="Require staff verification" tone="purple"/>
     <Metric icon={<Zap/>} label="Model status" value="Active" foot="ML classification enabled" tone="green"/>
    </div>
    <div className="gridmain">
     <section className="panel submitpanel" id="submit"><div className="panelhead"><div><h2>Submit a banking request</h2><p>Enter a customer message for ML-assisted classification.</p></div><span className="tag">NEW REQUEST</span></div>
      <form onSubmit={submit}><label htmlFor="request">CUSTOMER MESSAGE</label><textarea id="request" value={text} onChange={e=>setText(e.target.value)} placeholder="Example: I noticed an unauthorized transaction on my account..." rows={4}/><div className="formfoot"><span>{text.length} characters</span><button className="primary" disabled={loading||!text.trim()}>{loading?'Classifying…':<>Classify request <Send size={15}/></>}</button></div></form>
      {error&&<div className="alert error">{error}</div>}{notice&&<div className="alert success">{notice}</div>}
      {lastResult&&<div className="result"><b>API response</b><pre>{JSON.stringify(lastResult,null,2)}</pre></div>}
      <div className="disclaimer"><ShieldCheck size={16}/><span>Classification is decision support only. High-risk requests must be reviewed by an authorised human. No banking actions are executed.</span></div>
     </section>
     <section className="panel modelpanel"><div className="panelhead"><div><h2>Model insights</h2><p>Current evaluation snapshot</p></div><span className="modelicon"><Zap size={18}/></span></div><div className="accuracy"><strong>93.3%</strong><span>Holdout accuracy</span></div><div className="bar"><i/></div><div className="modelstats"><div><span>Macro F1 score</span><b>0.933</b></div><div><span>Evaluation set</span><b>30 samples</b></div><div><span>Method</span><b>TF-IDF + Logistic Regression</b></div></div><div className="note"><CircleHelp size={15}/> Synthetic test data only; this is not evidence of real-world banking accuracy.</div></section>
    </div>
    <section className="panel queue" id="requests"><div className="panelhead queuehead"><div><h2>Recent requests</h2><p>Review and monitor classified customer requests.</p></div><button className="outline" onClick={()=>{setItems(samples);setFilter('All requests')}}>Reset demo data</button></div><div className="toolbar"><div className="search"><Search size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search requests..."/></div><select value={filter} onChange={e=>setFilter(e.target.value)}><option>All requests</option><option>Needs review</option><option>Critical</option><option>High</option><option>Normal</option><option>Low</option></select></div>
     <div className="tablewrap"><table><thead><tr><th>REQUEST</th><th>CATEGORY</th><th>PRIORITY</th><th>STATUS</th><th>CONFIDENCE</th><th>RECEIVED</th></tr></thead><tbody>{visible.map(x=><tr key={x.id}><td><b className="reqid">{x.id}</b><span className="reqtext">{x.text}</span></td><td>{x.category}</td><td><span className={`priority ${x.priority.toLowerCase()}`}>{x.priority}</span></td><td><span className={`status ${x.humanReview?'review':x.status==='Resolved'?'resolved':'open'}`}>{x.status}</span></td><td>{x.confidence!==undefined?`${Math.round(x.confidence*100)}%`:'—'}</td><td className="muted">{x.createdAt}</td></tr>)}</tbody></table>{visible.length===0&&<div className="empty">No matching requests found.</div>}</div><div className="tablefoot">Showing {visible.length} of {items.length} requests <span>Demo entries are illustrative; newly submitted requests use the connected API.</span></div>
    </section>
    <footer>BankOps Operations Intelligence <span>Prototype · Synthetic data · Human-in-the-loop</span></footer>
   </section>
  </main>
 </div>
}
function Metric({icon,label,value,foot,tone}:{icon:React.ReactNode,label:string,value:string,foot:string,tone:string}) {return <div className="metric"><div className={`metricicon ${tone}`}>{icon}</div><div className="metriclabel">{label}</div><div className="metricvalue">{value}</div><div className="metricfoot">{foot}</div></div>}
export default App