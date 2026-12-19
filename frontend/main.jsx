import {Morning} from './Arrival'
import React,{useState,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {GraduationCap, ArrowRight, ArrowLeft, Plus, Minus, Users} from 'lucide-react'
import '@fontsource-variable/manrope'
import './style.css'
import {api} from './api'
import sample from './example.json'
import Room from './Room'

const next=text=><>{text}<ArrowRight/></>

function App(){
  const preview=location.hash==='#sinif'
  const [step,go]=useState(preview?2:0), [exam,set]=useState(preview?sample:null), [count,size]=useState(10)
  const [busy,wait]=useState(false), [err,error]=useState(''), [run,start]=useState(null)
  const [events,log]=useState([]), [report,show]=useState(null)
  useEffect(()=>{
    function openPreview(){
      if(location.hash==='#sinif' && !run && step===0){set(sample);size(10);go(2)}
    }
    window.addEventListener('hashchange',openPreview)
    return ()=>window.removeEventListener('hashchange',openPreview)
  },[step,run])
  useEffect(()=>{window.scrollTo(0,0);error('')},[step])
  useEffect(()=>{
    if(!run)return
    let active=true
    const close=api.stream(run,e=>{
      log(old=>[e,...old])
      if(e.tip==='hata') error(e.mesaj)
      if(e.tip==='bitti'||e.son){
        close()
        if(e.tip==='bitti')api.report(run).then(r=>{if(active)show(r)}).catch(e=>active&&error(e.message))
      }
    })
    return ()=>{active=false;close()}
  },[run])
  async function perform(task){
    wait(true);error('')
    try{await task()}catch(e){error(e.message==='Failed to fetch'?'Sunucuya ulaşılamadı.':e.message)}finally{wait(false)}
  }
  function upload(data){
    set({...data,missing:data.sorular.filter(q=>!q.anahtar).map(q=>q.id)})
    go(1)
  }

  const running=run&&!events.some(e=>e.tip==='bitti'||e.son)
  if(!step)return <Morning busy={busy} error={err} onFile={file=>perform(async()=>upload(await (await import('./pdf')).read(file)))} preview={()=>{set(sample);size(10);go(2)}}/>
  return <>
    <header><div className="row">
      <strong><GraduationCap size={32}/> Prova Sınıfı</strong>
      {step>0&&<small>{['','01 · Mevcut','02 · Sınıf'][step]}</small>}
    </div></header>
    <main className={step===1?'pick':''}>
      {step>0&&!running&&<button className="back" disabled={busy} onClick={()=>{history.replaceState(null,"",location.pathname);start(null);log([]);show(null);go(step-1)}}><ArrowLeft/> Geri</button>}
      {step===1&&<section className="pickBoard counter">
        <small>{exam.baslik} · {exam.sorular.length} soru</small>
        <h1>Sınıf kaç kişi olsun?</h1>
        <div className="row"><button aria-label="Azalt" disabled={count===4} onClick={()=>size(count-1)}><Minus/></button><strong>{count}</strong><button aria-label="Artır" disabled={count===20} onClick={()=>size(count+1)}><Plus/></button></div>
        <input type="range" min="4" max="20" aria-label="Öğrenci sayısı" value={count} onChange={e=>size(+e.target.value)}/>
        <div className="row"><small>4 öğrenci</small><small>20 öğrenci</small></div>
        {!!exam.missing?.length&&<fieldset className="keys">
          <legend>Eksik cevap anahtarı</legend>
          {exam.sorular.filter(q=>exam.missing.includes(q.id)).map(q=>
            <label key={q.id}>{q.id}. {q.metin}
              <select value={q.anahtar} onChange={e=>set({...exam,sorular:exam.sorular.map(item=>item.id===q.id?{...item,anahtar:e.target.value}:item)})}>
                <option value="">Doğru şıkkı seç</option>
                {Object.entries(q.siklar).map(([k,v])=><option key={k} value={k}>{k}) {v}</option>)}
              </select>
            </label>)}
        </fieldset>}
        <button className="primary" disabled={exam.sorular.some(q=>!q.anahtar)} onClick={()=>go(2)}><Users/> Sınıfa geç</button>
      </section>}
      {step===2&&<>
        <div className="board row"><div><h2>{exam.baslik}</h2>{count} öğrenci · {exam.sorular.length} soru</div>
        {!run?<button className="primary" disabled={busy} onClick={()=>perform(async()=>start(await api.start({baslik:exam.baslik,sorular:exam.sorular},count)))}>{next('Sınavı başlat')}</button>:running?'Prova sürüyor…':'Prova sona erdi'}</div>
        <Room count={count} exam={exam} events={events} running={running} started={!!run||busy}/>
        {report&&<section className="paper"><h2>Prova raporu</h2>{report.ozet}
          {report.turlar?.map(t=><p key={t.tur}>{t.tur===1?'İlk':'Son'} ortalama {t.ortalama} ({t.aralik.join('–')})</p>)}
        </section>}
      </>}
      {busy&&<p role="status">Hazırlanıyor…</p>}
      {err&&<p role="alert">{err}</p>}
    </main>
  </>
}
createRoot(document.getElementById('root')).render(<App/>)
