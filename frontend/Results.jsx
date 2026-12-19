import React from 'react'
import {ArrowLeft,BookOpen} from 'lucide-react'
import {firstRound,levels,estimate} from './levels'
import './results.css'

const num=n=>n.toLocaleString('tr-TR',{maximumFractionDigits:2})

export default function Results({exam,runCount,events,complete,err,back,mix}){
  const students=firstRound(runCount,exam,events)
  const done=students.filter(s=>s.score!==null)
  const questions=events.find(e=>e.tip==='basladi')?.sorular??exam.sorular
  const average=done.length?done.reduce((sum,s)=>sum+s.score,0)/done.length:null
  const projected=mix&&estimate(done,mix)
  return <div className="academic results">
    <nav><div className="brand"><BookOpen/>Prova Sınıfı</div>
      <button onClick={back}><ArrowLeft/>Geri</button>
    </nav>
    <main>
      <h1>{exam.baslik}</h1>
      <p>{runCount} öğrenci · {questions.length} soru {events.some(e=>e.tekrar_oynatma)&&<b> · Kayıttan</b>}</p>
      {err&&<p role="alert">{err}</p>}
      {!complete?<div role="status"><progress max={runCount} value={done.length}/> {done.length} / {runCount} öğrenci sınavı tamamladı.</div>:
        average===null?<p>Ortalama hesaplamak için yeterli yanıt alınamadı.</p>:<>
          <div className="metrics">
            <section>Sınıf ortalaması<b>{num(average)} / 100</b></section>
            <section>En yüksek puan<b>{num(Math.max(...done.map(s=>s.score)))}</b></section>
            <section>En düşük puan<b>{num(Math.min(...done.map(s=>s.score)))}</b></section>
          </div>
          <p>Her öğrenci için her sorunun yalnızca ilk yanıtı sayıldı. Boş bırakılan sorular puan kazandırmaz.</p>
          {done.length<students.length&&<p>{students.length-done.length} öğrencinin verileri eksik olduğu için hesaplamalara {done.length} öğrenci dahil edildi.</p>}
          {projected&&<p>{projected.average===null?
            projected.missing.join(', ')+' düzeyinde yeterli veri olmadığı için ağırlıklı tahmin hesaplanamadı.':
            <>Seçtiğiniz dağılıma göre ağırlıklı tahmin <b>{num(projected.average)} / 100</b></>}</p>}
          <h2>Öğrenci sonuçları</h2>
          {done.map(s=><details key={s.ad}>
            <summary>{s.name} · {levels[s.level]} · {s.correct}/{questions.length} doğru · {num(s.score)} puan</summary>
            {s.answers.map((a,i)=><p key={a.soru}><b>{a.soru}. soru · {a.cevap??'Boş'} · {a.cevap===questions[i].anahtar?'Doğru':'Doğru cevap '+questions[i].anahtar}</b> {a.gerekce} {a.itiraz}</p>)}
          </details>)}
          <h2>Soru analizi</h2>
          {questions.map((q,i)=>{
            const answers=done.map(s=>s.answers[i].cevap)
            const correct=answers.filter(a=>a===q.anahtar).length
            return <details key={q.id}>
              <summary>{q.id}. soru · {correct} doğru · %{num(100*correct/done.length)}</summary>
              <p>{q.metin}</p>
              {Object.entries(q.siklar).map(([key,text])=><p key={key}>{key}) {text} · {answers.filter(a=>a===key).length} öğrenci {key===q.anahtar&&<b>✓ Doğru cevap</b>}</p>)}
              <p>Boş · {answers.filter(a=>!a).length} öğrenci</p>
            </details>
          })}
        </>}
    </main>
  </div>
}
