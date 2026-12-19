import React,{useState,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {GraduationCap, ArrowRight, ArrowLeft, FileUp, PencilLine, BookOpen, Trash2, Plus, Minus, Users} from 'lucide-react'
import '@fontsource-variable/manrope'
import './style.css'
import {api} from './api'
import sample from './example.json'
import {Desk} from './Students'

const blank=()=>({metin:'',siklar:{A:'',B:'',C:'',D:''},anahtar:''})
const next=text=><>{text}<ArrowRight/></>

function Editor({exam,set,submit}) {
  const {baslik,sorular}=exam
  function update(i,change){
    set({...exam,sorular:sorular.map((q,j)=>i===j?{...q,...change}:q)})
  }
  return <form onSubmit={submit}>
    <h1>Sınavı kontrol et</h1>
    <p>Soru metinlerini ve şıkları kontrol et. Doğru cevabı harfine dokunarak seç.</p>
    <input required pattern=".*\S.*" placeholder="Sınav adı" aria-label="Sınav adı" maxLength={200} value={baslik} onChange={e=>set({...exam,baslik:e.target.value})}/>
    {sorular.map((q,i)=>{
      const keys=Object.keys(q.siklar), last=keys.at(-1)
      return <section className="paper" key={i}>
        <div className="row"><b>{i+1}. Soru</b><button type="button" aria-label="Soruyu sil" disabled={sorular.length===1} onClick={()=>set({...exam,sorular:sorular.filter((_,j)=>j!==i)})}><Trash2/></button></div>
        <textarea required maxLength={2000} placeholder="Soruyu buraya yaz…" aria-label="Soru metni" value={q.metin} onChange={e=>update(i,{metin:e.target.value})}/>
        {keys.map(k=><div className="choice" key={k}>
          <label><input type="radio" name={'key'+i} required checked={q.anahtar===k} onChange={()=>update(i,{anahtar:k})}/><b>{k}</b></label>
          <input required pattern=".*\S.*" maxLength={500} placeholder={k+' şıkkı'} aria-label={k+' şıkkı'} value={q.siklar[k]} onChange={e=>update(i,{siklar:{...q.siklar,[k]:e.target.value}})}/>
        </div>)}
        <div className="row">
          <button type="button" disabled={keys.length>=6} onClick={()=>update(i,{siklar:{...q.siklar,[[...'ABCDEF'].find(k=>!keys.includes(k))]:''}})}><Plus/> Şık ekle</button>
          <button type="button" disabled={keys.length<=2} onClick={()=>{
            const siklar={...q.siklar}
            delete siklar[last]
            update(i,{siklar,anahtar:last===q.anahtar?'':q.anahtar})
          }}><Minus/> Son şıkkı sil</button>
        </div>
      </section>
    })}
    <div className="row"><button type="button" disabled={sorular.length>=30} onClick={()=>set({...exam,sorular:[...sorular,blank()]})}><Plus/> Soru ekle</button><button className="primary">{next('Devam et')}</button></div>
  </form>
}

function App(){
  const preview=location.hash==='#sinif'
  const [step,go]=useState(preview?4:0), [exam,set]=useState(preview?sample:null), [count,size]=useState(10)
  const [busy,wait]=useState(false), [err,error]=useState(''), [run,start]=useState(null)
  const [events,log]=useState([]), [report,show]=useState(null)
  useEffect(()=>{
    function openPreview(){
      if(location.hash==='#sinif' && !run && step===0){set(sample);size(10);go(4)}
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
  function edit(data){set(data);go(2)}
  const answers=events.filter(e=>e.tip==='ogrenci_cevapladi')
  const running=run&&!events.some(e=>e.tip==='bitti'||e.son)
  if(!step)return <main className="landing">
    <div className="cover">
      <img src={new URL('./desk.png',import.meta.url).href} alt="Prova Sınıfı · Öğretmenin çalışma masası"/>
      <button aria-label="Sınav Oluştur" onClick={()=>go(1)}/>
    </div>
    <button className="peek" onClick={()=>{set(sample);size(10);go(4)}}>Örnek sınıfı gör <ArrowRight size={16}/></button>
  </main>
  return <>
    <header><div className="row">
      <strong><GraduationCap size={32}/> Prova Sınıfı</strong>
      {step>0&&<small>{['','01 · Sorular','01 · Sorular','02 · Mevcut','03 · Sınıf'][step]}</small>}
    </div></header>
    <main>
      {step>0&&!running&&<button className="back" disabled={busy} onClick={()=>{history.replaceState(null,"",location.pathname);start(null);log([]);show(null);go(step-1)}}><ArrowLeft/> Geri</button>}
      {step===1&&<>
        <h1>Soruları nasıl ekleyelim?</h1>
        <p>Her yöntemde soruları ve cevap anahtarını düzenleyebilirsin.</p>
        <div className="methods">
          <label className="method"><FileUp/><b>PDF yükle</b><span>Numaralı sorular ve A) B) biçiminde şıklar içeren metin tabanlı PDF seç.</span><ArrowRight/>
            <input type="file" accept=".pdf" disabled={busy} onChange={e=>{
              const file=e.target.files[0];e.target.value=''
              if(file)perform(async()=>edit(await (await import('./pdf')).read(file)))
            }}/>
          </label>
          <button className="method" disabled={busy} onClick={()=>edit({baslik:'',sorular:[blank()]})}><PencilLine/><b>Elle oluştur</b><span>Soruları tek tek yaz ve doğru şıkları işaretle.</span><ArrowRight/></button>
          <button className="method" disabled={busy} onClick={()=>perform(async()=>edit(await api.example().catch(()=>sample)))}><BookOpen/><b>Örnek sınavı yükle</b><span>Hazır sorularla sınıfın nasıl çalıştığını gör.</span><ArrowRight/></button>
        </div>
        {exam&&<button onClick={()=>go(2)} disabled={busy}>Taslağa dön <ArrowRight/></button>}
      </>}
      {step===2&&<Editor exam={exam} set={set} submit={e=>{
        e.preventDefault()
        if(exam.sorular.some(q=>!q.metin.trim()||q.metin.length>2000||Object.values(q.siklar).some(v=>v.length>500)))return error('Soru metinlerini ve şık uzunluklarını kontrol et.')
        set({...exam,sorular:exam.sorular.map((q,i)=>({...q,id:i+1}))});go(3)
      }}/>}
      {step===3&&<section className="paper counter">
        <small>{exam.baslik} · {exam.sorular.length} soru</small>
        <h1>Sınıf kaç kişi olsun?</h1>
        <div className="row"><button aria-label="Azalt" disabled={count===4} onClick={()=>size(count-1)}><Minus/></button><strong>{count}</strong><button aria-label="Artır" disabled={count===20} onClick={()=>size(count+1)}><Plus/></button></div>
        <input type="range" min="4" max="20" aria-label="Öğrenci sayısı" value={count} onChange={e=>size(+e.target.value)}/>
        <div className="row"><small>4 öğrenci</small><small>20 öğrenci</small></div>
        <button className="primary" onClick={()=>go(4)}><Users/> Sınıfa geç</button>
      </section>}
      {step===4&&<>
        <div className="board row"><div><h2>{exam.baslik}</h2>{count} öğrenci · {exam.sorular.length} soru</div>
        {!run?<button className="primary" disabled={busy} onClick={()=>perform(async()=>start(await api.start(exam,count)))}>{next('Sınavı başlat')}</button>:running?'Prova sürüyor…':'Prova sona erdi'}</div>
        <div className="classroom"><div className="room"><Desk teacher i={20}/><div className="seats">{Array.from({length:count},(_,i)=><Desk key={i} i={i} running={running} answer={answers.find(a=>a.ogrenci==='Ogrenci-'+(i+1))}/>)}</div></div>
        <aside className="paper"><b>Başöğretmen</b>
          {!events.length&&<p>{run?'Bağlanıyor…':'Sınıf hazır. Sınav başladığında kararlar burada görünecek.'}</p>}
          {events.filter(e=>e.tip==='karar'||e.tip==='duzeltildi').map((e,i)=><p key={i}>{e.metin||e.aciklama}</p>)}
        </aside></div>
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


