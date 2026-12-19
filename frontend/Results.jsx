import React from 'react'
import {ArrowLeft,BookOpen} from 'lucide-react'
import {firstRound,levels,estimate,warningStudent} from './levels'
import {Decisions} from './Room'
import Analysis,{Question} from './Analysis'
import {review} from './review'
import {tidy} from './names'
import './results.css'

const num=n=>n.toLocaleString('tr-TR',{maximumFractionDigits:2})

function Student({s,events,questions}){
  const objections=events.filter(e=>e.tip==='ogrenci_cevapladi'&&e.ogrenci===s.ad&&e.itiraz?.trim()).reverse()
  return <section className="studentCard">
    <strong>{s.name}</strong> · {[s.personality,levels[s.level]].filter(Boolean).join(' · ')}
    {s.timeout&&<small className="timeout">Zaman aşımı</small>}
    {objections.map((a,i)=><blockquote key={i}>{a.soru}. soru · {a.itiraz}</blockquote>)}
    <details>
      <summary>{s.score===null?'Yanıtlar eksik':s.correct+'/'+s.answers.length+' doğru · '+num(s.score)+' puan'}</summary>
      {s.answers.map((a,i)=>a&&<p key={a.soru}><b>{a.soru}. soru · {a.cevap??'Boş'} · {a.cevap===questions[i].anahtar?'Doğru':'Doğru cevap '+questions[i].anahtar}</b> {a.gerekce}</p>)}
    </details>
  </section>
}

export default function Results({exam,runCount,events,report,err,back,mix}){
  const students=firstRound(runCount,exam,events)
  const done=students.filter(s=>s.score!==null)
  const questions=events.find(e=>e.tip==='basladi')?.sorular??exam.sorular
  const items=questions.map(q=>review(q,events,report))
  const average=done.length?done.reduce((sum,s)=>sum+s.score,0)/done.length:null
  const projected=mix&&estimate(done,mix)
  const stat=tur=>events.find(e=>e.tip==='istatistik'&&e.tur===tur)??report?.turlar?.find(t=>t.tur===tur)
  const before=stat(1), after=stat(2)
  const finished=events.some(e=>e.tip==='bitti')
  const running=!finished&&!err
  const ready=before||!running
  const warnings=events.filter(e=>e.tip==='hata'&&e.son===false&&!students.some(s=>s.ad===warningStudent(e)))
  return <div className="academic results">
    <nav><div className="brand"><BookOpen/>Prova Sınıfı</div>
      <button onClick={back}><ArrowLeft/>Geri</button>
    </nav>
    <main>
      <h1>{exam.baslik}</h1>
      <p>{students.length>0&&students.length+' öğrenci · '}{questions.length} soru {!runCount&&<b> · Kayıttan</b>}</p>
      {err&&<p role="alert">{err}</p>}
      {!ready?<div role="status"><progress max={students.length||1} value={done.length}/> {students.length?done.length+' / '+students.length+' öğrenci sınavı tamamladı.':'Sınav başlıyor…'}</div>:<>
        {average!==null&&<>
          <div className="metrics">
            <section>Sınıf ortalaması<b>{num(average)} / 100</b></section>
            <section>En yüksek puan<b>{num(Math.max(...done.map(s=>s.score)))}</b></section>
            <section>En düşük puan<b>{num(Math.min(...done.map(s=>s.score)))}</b></section>
          </div>
          <p>Puanlar her öğrencinin ilk yanıtlarına dayanır. Boş cevaplar puan kazandırmaz.</p>
        </>}
        {done.length<students.length&&<p>Eksik veriler nedeniyle {students.length-done.length} öğrenci hesaplamaya dahil edilmedi.</p>}
        {projected&&<p>{projected.average===null?
          projected.missing.join(', ')+' düzeyinde yeterli veri olmadığı için ağırlıklı tahmin hesaplanamadı.':
          <>Seçtiğiniz dağılıma göre ağırlıklı tahmin <b>{num(projected.average)} / 100</b></>}</p>}
        {before&&after&&<section className="impact"><strong>Düzeltmenin sınıf ortalamasına etkisi</strong>
          <div>Önce <b>{num(before.ortalama)}</b> → Sonra <b>{num(after.ortalama)}</b></div>
        </section>}
      </>}
      <Decisions events={events} running={running}/>
      {warnings.length>0&&<small>Bazı incelemeler zamanında tamamlanamadı.</small>}
      {finished&&!report&&!err&&<p role="status">Rapor hazırlanıyor…</p>}
      {report&&<>
        <h2>Başöğretmen özeti</h2>
        <p className="reportSummary">{tidy(report.ozet?.replace(/\*\*/g,''))}</p>
        <details className="finalExam"><summary>Düzeltilmiş sınav · {items.length} soru</summary>
          {items.map(({final:q})=><section key={q.id}><h3>{q.id}. soru</h3><Question q={q}/></section>)}
        </details>
      </>}
      {ready&&<>
        <h2>Soru analizi</h2>
        {items.map((item,i)=><Analysis key={item.question.id} item={item} answers={done.map(s=>s.answers[i].cevap)}/>)}
      </>}
      <h2>Öğrenci sonuçları</h2>
      <div className="studentGrid">{students.map(s=><Student key={s.ad} s={s} questions={questions} events={events}/>)}</div>
    </main>
  </div>
}
