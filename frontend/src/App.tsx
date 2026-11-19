import { useEffect, useMemo, useRef, useState } from "react";
import { NavLink, Route, Routes, useNavigate } from "react-router-dom";
import axios from "axios";
import { Activity, Archive, ArrowUpRight, CheckCircle2, ChevronRight, Download, FileText, FolderOpen, LayoutDashboard, Loader2, Moon, Search, Settings, Sun, Trash2, UploadCloud, WandSparkles, XCircle } from "lucide-react";

const api = axios.create({ baseURL: "http://localhost:8000" });
type DocumentItem = { id:string; name:string; size:number; pages:number; source:string; created_at:string; job_count:number };

function sizeLabel(bytes:number) { return bytes < 1048576 ? `${Math.max(1,Math.round(bytes/1024))} KB` : `${(bytes/1048576).toFixed(1)} MB`; }

function Shell() {
  const [dark,setDark]=useState(false);
  useEffect(() => { document.documentElement.classList.toggle("dark", dark); }, [dark]);
  const links=[[ "/",LayoutDashboard,"Dashboard"],["/upload",UploadCloud,"Upload"],["/library",FolderOpen,"Library"],["/activity",Activity,"Live agent"],["/booklet",Archive,"Booklet"],["/settings",Settings,"Settings"]] as const;
  return <div className="app-shell"><aside><div className="brand"><span className="brand-mark"><FileText size={20}/></span><span>PDF <b>wala.ai</b></span></div><nav>{links.map(([to,Icon,label])=><NavLink key={to} to={to} end={to==="/"}><Icon size={18}/><span>{label}</span></NavLink>)}</nav><button className="theme-button" onClick={()=>setDark(v=>!v)}>{dark?<Sun size={17}/>:<Moon size={17}/>}<span>{dark?"Light":"Dark"} mode</span></button></aside><main><Routes><Route path="/" element={<Dashboard/>}/><Route path="/upload" element={<UploadPage/>}/><Route path="/library" element={<Library/>}/><Route path="/activity" element={<ActivityPage/>}/><Route path="/booklet" element={<BookletPage/>}/><Route path="/settings" element={<SettingsPage/>}/></Routes></main></div>;
}

export default Shell;

function Dashboard(){
  const navigate=useNavigate();
  const [data,setData]=useState<any>(null);
  useEffect(()=>{api.get("/api/dashboard").then(r=>setData(r.data)).catch(()=>setData({documents:[],stats:{documents:0,completed_jobs:0,pages_processed:0,active_jobs:0}}));},[]);
  const s=data?.stats;
  return <div className="page"><header className="topbar"><div><p className="eyebrow">WORKSPACE</p><h1>Good morning</h1></div><button className="primary" onClick={()=>navigate("/upload")}><UploadCloud size={18}/> Upload PDF</button></header>
  <section className="hero"><div><span className="pill"><WandSparkles size={14}/> AI document discovery</span><h2>Find it. Fetch it. Verify it.<br/><em>Make it a PDF.</em></h2><p>Turn a PDF full of resource links into an organised, verified document collection.</p><button className="light-button" onClick={()=>navigate("/upload")}>Start a new collection <ChevronRight size={17}/></button></div><div className="hero-art"><div className="paper paper-one"><FileText/><span/></div><div className="paper paper-two"><CheckCircle2/><span/></div><div className="orbit"/></div></section>
  <section className="stats-grid"><Stat icon={<FolderOpen/>} label="Documents" value={s?.documents??0} tone="violet"/><Stat icon={<CheckCircle2/>} label="Downloads completed" value={s?.completed_jobs??0} tone="green"/><Stat icon={<Archive/>} label="Pages processed" value={s?.pages_processed??0} tone="blue"/><Stat icon={<Activity/>} label="Active jobs" value={s?.active_jobs??0} tone="amber"/></section>
  <section className="panel"><div className="panel-heading"><div><p className="eyebrow">RECENT</p><h3>Recent projects</h3></div><button className="text-button" onClick={()=>navigate("/library")}>View library <ArrowUpRight size={15}/></button></div>{data?.documents?.length?<div className="document-grid">{data.documents.map((d:DocumentItem)=><DocumentCard key={d.id} doc={d}/>)}</div>:<Empty icon={<FileText/>} title="No collections yet" text="Upload a PDF or import from a public URL to begin." action="Upload document" onAction={()=>navigate("/upload")}/>}</section></div>;
}

function Stat({icon,label,value,tone}:{icon:React.ReactNode;label:string;value:number;tone:string}){return <article className="stat"><div className={`stat-icon ${tone}`}>{icon}</div><div><span>{label}</span><strong>{value}</strong></div></article>}
function DocumentCard({doc}:{doc:DocumentItem}){return <article className="doc-card"><div className="doc-icon"><FileText/></div><div className="doc-copy"><h4>{doc.name}</h4><p>{doc.pages} pages · {sizeLabel(doc.size)}</p></div><ChevronRight size={18}/></article>}
function Empty({icon,title,text,action,onAction}:{icon:React.ReactNode;title:string;text:string;action:string;onAction:()=>void}){return <div className="empty"><div>{icon}</div><h4>{title}</h4><p>{text}</p><button className="secondary" onClick={onAction}>{action}</button></div>}

function UploadPage(){
  const navigate=useNavigate(),input=useRef<HTMLInputElement>(null);
  const [file,setFile]=useState<File|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(""),[preview,setPreview]=useState<any>(null);
  async function upload(){if(!file)return;setBusy(true);setError("");const form=new FormData();form.append("file",file);try{const r=await api.post("/api/documents/upload",form);setPreview(r.data)}catch(e:any){setError(e.response?.data?.detail||"Upload failed.")}finally{setBusy(false)}}
  return <div className="page narrow"><header className="topbar"><div><p className="eyebrow">NEW COLLECTION</p><h1>Upload a document</h1></div></header><section className="panel upload-panel" onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();setFile(e.dataTransfer.files[0]||null)}}><input ref={input} type="file" accept=".pdf,application/pdf" hidden onChange={e=>setFile(e.target.files?.[0]||null)}/><div className="upload-icon"><UploadCloud/></div><h3>{file?file.name:"Drop your PDF here"}</h3><p>{file?sizeLabel(file.size):"PDF only · Maximum 50 MB"}</p><button className="secondary" onClick={()=>input.current?.click()}>{file?"Change file":"Browse files"}</button>{error&&<div className="alert error"><XCircle size={17}/>{error}</div>}{preview&&<div className="alert success"><CheckCircle2 size={17}/><span><b>PDF ready</b><br/>{preview.pages} pages detected</span></div>}</section>
  <section className="panel config-panel"><h3>Collection options</h3><div className="form-grid"><label>Classes<select defaultValue="Both"><option>Class 10</option><option>Class 12</option><option>Both classes</option><option>All classes</option></select></label><label>Subjects<select defaultValue="All subjects"><option>All subjects</option><option>Selected subjects</option></select></label><label>Document types<div className="checks"><label><input type="checkbox" defaultChecked/> Question papers</label><label><input type="checkbox" defaultChecked/> Answer keys</label><label><input type="checkbox" defaultChecked/> Marking schemes</label></div></label></div></section><div className="page-actions"><button className="secondary" onClick={()=>navigate("/")}>Cancel</button><button className="primary" disabled={!file||busy} onClick={upload}>{busy?<><Loader2 className="spin" size={18}/> Processing</>:preview?<><WandSparkles size={18}/> Start analysis</>:<>Upload & analyse <ChevronRight size={18}/></>}</button></div></div>;
}

function Library(){
  const [docs,setDocs]=useState<DocumentItem[]>([]),[search,setSearch]=useState("");
  useEffect(()=>{api.get("/api/documents").then(r=>setDocs(r.data)).catch(()=>setDocs([]));},[]);
  const filtered=useMemo(()=>docs.filter(d=>d.name.toLowerCase().includes(search.toLowerCase())),[docs,search]);
  async function remove(id:string){await api.delete(`/api/documents/${id}`);setDocs(v=>v.filter(d=>d.id!==id))}
  return <div className="page"><header className="topbar"><div><p className="eyebrow">DOCUMENTS</p><h1>Library</h1></div><NavLink to="/upload" className="primary"><UploadCloud size={18}/> Upload</NavLink></header><section className="panel"><div className="library-toolbar"><div className="search"><Search size={17}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search documents"/></div></div><div className="table"><div className="table-row table-head"><span>Document</span><span>Pages</span><span>Size</span><span>Status</span><span>Actions</span></div>{filtered.map(d=><div className="table-row" key={d.id}><span className="table-name"><div className="tiny-file"><FileText/></div><b>{d.name}</b></span><span>{d.pages}</span><span>{sizeLabel(d.size)}</span><span><b className="status verified">Verified</b></span><span className="row-actions"><a href={`http://localhost:8000/api/documents/${d.id}/download`}><Download size={16}/></a><button onClick={()=>remove(d.id)} aria-label="Delete"><Trash2 size={16}/></button></span></div>)}</div></section></div>;
}

function ActivityPage(){
  const [jobs,setJobs]=useState<any[]>([]);
  useEffect(()=>{const load=()=>api.get("/api/jobs").then(r=>setJobs(r.data)).catch(()=>{});load();const id=setInterval(load,1500);return()=>clearInterval(id)},[]);
  return <div className="page"><header className="topbar"><div><p className="eyebrow">PROCESS MONITOR</p><h1>Live agent</h1></div><span className="live-pill"><span/>Live</span></header><div className="progress-layout">{jobs.length?<><section className="panel current-job"><div className="job-heading"><div><span className="eyebrow">CURRENT TASK</span><h3>{jobs[0].title}</h3></div><Loader2 className="spin"/></div><div className="progress-track"><span style={{width:`${jobs[0].progress}%`}}/></div><div className="progress-meta"><span>{jobs[0].progress}% complete</span><b>{jobs[0].status}</b></div><pre>{jobs[0].result||jobs[0].error||"Processing document..."}</pre></section><section className="panel stages"><h3>Agent stages</h3>{["PDF analysis","Link extraction","Classification","Discovery","Verification","Organisation","Compilation"].map((x,i)=><div className="stage" key={x}><span className={i<4?"done":""}>{i<4?<CheckCircle2/>:<Activity/>}</span><b>{x}</b><small>{i<4?"Completed":"Ready"}</small></div>)}</section></>:<section className="panel"><Empty icon={<Activity/>} title="No active collection" text="Start a document analysis job from the library." action="Open library" onAction={()=>location.assign("/library")}/></section>}</div></div>;
}

function BookletPage(){
  const [docs,setDocs]=useState<DocumentItem[]>([]),[selected,setSelected]=useState<string[]>([]),[busy,setBusy]=useState(false);
  useEffect(()=>{api.get("/api/documents").then(r=>setDocs(r.data)).catch(()=>setDocs([]));},[]);
  async function generate(){if(!selected.length||busy)return;setBusy(true);try{const r=await api.post(`/api/booklet/${selected[0]}`,{}, {responseType:"blob"});const url=URL.createObjectURL(r.data);window.open(url,"_blank")}finally{setBusy(false)}}
  return <div className="page narrow"><header className="topbar"><div><p className="eyebrow">OUTPUT</p><h1>Booklet builder</h1></div></header><section className="panel"><h3>Select source documents</h3><div className="select-list">{docs.map(d=><label key={d.id}><input type="checkbox" checked={selected.includes(d.id)} onChange={()=>setSelected(v=>v.includes(d.id)?v.filter(x=>x!==d.id):[...v,d.id])}/><FileText/><span><b>{d.name}</b><small>{d.pages} pages</small></span></label>)}</div>{!docs.length&&<p className="muted">Upload a PDF first.</p>}</section><section className="panel config-panel"><h3>Output options</h3><div className="checks"><label><input type="checkbox" defaultChecked/> Contents page</label><label><input type="checkbox" defaultChecked/> Section separators</label><label><input type="checkbox"/> Subject-wise PDFs</label></div></section><div className="page-actions"><button className="primary" disabled={!selected.length||busy} onClick={generate}>{busy?<Loader2 className="spin"/>:<Archive size={18}/>} Generate booklet</button></div></div>;
}

function SettingsPage(){
  const [prefs,setPrefs]=useState<any>({});
  useEffect(()=>{api.get("/api/preferences").then(r=>setPrefs(r.data)).catch(()=>setPrefs({theme:"light",language:"English",demo_mode:true}));},[]);
  async function save(key:string,value:any){const next={...prefs,[key]:value};setPrefs(next);await api.put("/api/preferences",{preferences:{[key]:value}})}
  return <div className="page narrow"><header className="topbar"><div><p className="eyebrow">PREFERENCES</p><h1>Settings</h1></div></header><section className="panel settings-panel"><h3>AI provider</h3><div className="setting-row"><div><b>Gemini API</b><p>Optional. Rule-based mode is active when no key is configured.</p></div><span className="status pending">Not configured</span></div><h3>Application</h3><label className="setting-row"><div><b>Language</b><p>Interface and report language</p></div><select value={prefs.language||"English"} onChange={e=>save("language",e.target.value)}><option>English</option><option>French</option><option>Hindi</option></select></label><label className="setting-row"><div><b>Demo mode</b><p>Enable safe sample workflows</p></div><input type="checkbox" checked={!!prefs.demo_mode} onChange={e=>save("demo_mode",e.target.checked)}/></label></section></div>;
}
