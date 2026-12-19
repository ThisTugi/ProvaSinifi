import React,{useRef,useState} from 'react'
import {BookOpen,Upload,ArrowRight,ArrowLeft,FileText,Check,Plus,Minus} from 'lucide-react'
import Distribution from './Distribution'
import './academic.css'

export function Academic({exam,set,count,size,step,go,busy,error,onFile,preview,analyze,mix,change,isSample}){
  const file=useRef(null)
  const home=()=>{history.replaceState(null,'',location.pathname);go(0);window.scrollTo(0,0)}
  const upload=()=>file.current.click()
  const about=()=>{
    go(0)
    requestAnimationFrame(()=>document.getElementById('hakkinda')?.scrollIntoView())
  }
  return <div className="academic">
    <input type="file" hidden accept=".pdf,application/pdf" ref={file} onChange={e=>{
      const pdf=e.target.files[0]
      e.target.value=''
      if(pdf)onFile(pdf)
    }}/>
    <nav aria-label="Ana menü">
      <button className="brand" disabled={busy} onClick={home}><BookOpen/>Prova Sınıfı</button>
      <button aria-current={!step?'page':undefined} disabled={busy} onClick={home}>Ana Sayfa</button>
      <button disabled={busy} onClick={about}>Hakkında</button>
    </nav>
    {error&&<p role="alert">{error}</p>}
    {step===0?<main>
      <section className="intro">
        <div><h1>Sınavınızı öğrencilerden önce deneyin.</h1>
        <p>Sanal sınıfınız soruları çözsün, olası hataları dersten önce görün.</p>
        <div className="actions">
          <button disabled={busy} className="green" onClick={upload}><Upload/>{busy?'PDF okunuyor…':'Sınavı Yükle'}</button>
          <button disabled={busy} onClick={preview}>Örnek sınavı aç</button>
        </div>
        <small>PDF formatında</small></div>
        <img src={new URL('./classroom.png',import.meta.url).href} alt="Güneş alan bir sınıfta tahtaya yazan öğretmen"/>
      </section>
      <section className="how"><h2>Nasıl çalışır?</h2>
        {['Sınavınızı PDF olarak yükleyin.','Sanal sınıfınız soruları çözsün.','Olası hataları dersten önce görün.'].map((s,i)=><div key={i}><b>{i+1}</b>{s}</div>)}
      </section>
      <section id="hakkinda"><h2>Prova Sınıfı hakkında</h2>
        <p>Prova Sınıfı, öğretmenlerin çoktan seçmeli sınavlarını uygulamadan önce değerlendirmelerine yardımcı olur. Farklı düzeylerdeki sanal öğrencilerin hangi sorularda zorlandığını ve hangi seçeneklerde yoğunlaştığını görebilirsiniz.</p>
        <div className="about-info">
          <div><h3>PDF nasıl hazırlanır?</h3>
            <p>Metin tabanlı bir PDF kullanın. Soruları numaralandırın ve seçenekleri A), B) şeklinde yazın. Dosyanın sonuna “Cevap Anahtarı 1-B 2-A” satırını ekleyebilir veya eksik cevapları yükleme sonrasında seçebilirsiniz.</p>
          </div>
          <div><h3>Sonuçlar ne anlatır?</h3>
            <p>Her sanal öğrencinin her soruya verdiği ilk yanıt puanlanır. Sınıf ortalamasını ve soru bazındaki yanıtları sınavınızı gözden geçirmek için kullanabilirsiniz. Gerçek sınıfınızın sonuçları farklı olabilir.</p>
          </div>
          <div><h3>İletişim</h3>
            <p>Sorularınızı, önerilerinizi ve karşılaştığınız sorunları bize e-posta ile iletebilirsiniz.</p>
            <a href="mailto:tugrahn7@gmail.com">tugrahn7@gmail.com</a>
          </div>
        </div>
        <button disabled={busy} onClick={home}>Başa dön ↑</button>
      </section>
    </main>:<Setup {...{exam,set,count,size,home,analyze,busy,mix,change,isSample}}/>}
  </div>
}

function SamplePreview({questions}){
  const [index,select]=useState(0)
  const q=questions[index]
  return <section className="samplePreview" aria-label="Örnek sınav soruları">
    <h2>Sınav soruları</h2>
    <div className="questionPicker">{questions.map((item,i)=>
      <button key={item.id} aria-label={item.id+'. soru'} aria-pressed={i===index} onClick={()=>select(i)}>{item.id}</button>
    )}</div>
    <div aria-live="polite">
      <p><b>{q.id}.</b> {q.metin}</p>
      <div className="sampleOptions">{Object.entries(q.siklar).map(([key,text])=>
        <span key={key} className={key===q.anahtar?'correctOption':undefined}>{key}) {text}{key===q.anahtar&&<Check aria-label="Doğru cevap" size={18}/>}</span>
      )}</div>
    </div>
    <details><summary>Cevap anahtarı</summary>
      <p>{questions.map(item=>item.id+'-'+item.anahtar).join(' · ')}</p>
    </details>
  </section>
}

function Setup({exam,set,count,size,home,analyze,busy,mix,change,isSample}){
  const missing=exam.sorular.some(q=>!q.anahtar)
  return <main className="setup">
    <button className="return" disabled={busy} onClick={home}><ArrowLeft/>Geri</button>
    <h1>Sınavınızı hazırlayın</h1>
    <p>Sınavı çözecek sanal öğrenci sayısını belirleyin.</p>
    <div className="settings">
      <section><h2>Sınıf mevcudu</h2>
        <div className="number">
          <button className="green" aria-label="Azalt" disabled={busy||count===4} onClick={()=>size(count-1)}><Minus/></button>
          <div>{count}<small>öğrenci</small></div>
          <button className="green" aria-label="Artır" disabled={busy||count===20} onClick={()=>size(count+1)}><Plus/></button>
        </div>
        <input disabled={busy} type="range" min="4" max="20" aria-label="Öğrenci sayısı" value={count} onChange={e=>size(+e.target.value)}/>
        <div className="row"><span>4</span><span>20</span></div>
        <div className="document"><FileText/><b>{exam.baslik}{exam.missing?'.pdf':''}</b><span>{exam.sorular.length} soru</span><Check/></div>
      </section>
      <Distribution {...{count,mix,change,busy}}/>
    </div>
    {isSample&&<SamplePreview questions={exam.sorular}/>}
    {!!exam.missing?.length&&<fieldset className="keys">
      <legend>Eksik cevap anahtarı</legend>
      {exam.sorular.filter(q=>exam.missing.includes(q.id)).map(q=>
        <label key={q.id}>{q.id}. {q.metin}
          <select disabled={busy} value={q.anahtar} onChange={e=>set({...exam,sorular:exam.sorular.map(item=>item.id===q.id?{...item,anahtar:e.target.value}:item)})}>
            <option value="">Doğru şıkkı seç</option>
            {Object.entries(q.siklar).map(([k,v])=><option key={k} value={k}>{k}) {v}</option>)}
          </select>
        </label>)}
    </fieldset>}
    <footer><BookOpen aria-hidden="true"/><button className="green" disabled={missing||busy} onClick={analyze}>{busy?'Başlatılıyor…':'Sonuçları getir'} <ArrowRight/></button></footer>
  </main>
}
