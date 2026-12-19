import Distribution from './Distribution'
import React from 'react'
import {ArrowLeft,BookOpen} from 'lucide-react'
import {firstRound,levels,estimate,defaults} from './levels'
import './results.css'

const num=value=>value==null?'—':value.toLocaleString('tr-TR',{maximumFractionDigits:2})
const percent=value=>value==null?'—':'%'+num(value*100)
function Question({q}) {
  return <div className="question"><b>{q.metin}</b>
    <p>{Object.entries(q.siklar).map(([k,v])=><span key={k}>{k}) {v} </span>)}</p>
    Cevap anahtarı <b>{q.anahtar}</b>
  </div>
}
export default function Results({exam,count,runCount,events,report,err,back,mix,change}){
  const rounds=report?.turlar??events.filter(e=>e.tip==='istatistik').reverse()
  const last=rounds.at(-1)
  const done=firstRound(runCount,exam,events).filter(s=>s.score!==null)
  const projected=estimate(done,mix??defaults(count))
  const warnings=events.filter(e=>e.tip==='hata'&&!e.son)
  const recorded=report?.tekrar_oynatma||events.some(e=>e.tekrar_oynatma)
  const latest=events.find(e=>e.tip==='karar')
  return <div className="academic results">
    <nav><div className="brand"><BookOpen/>Prova Sınıfı</div>
      {(err||report)&&<button onClick={back}><ArrowLeft/>Sınav Hazırlığı</button>}
    </nav>
    <main>
      <h1>{exam.baslik}</h1>
      <p>Analiz edilen sınıf · {runCount} öğrenci · {exam.sorular.length} soru {recorded&&<b> · Kayıttan</b>}</p>
      {err?<p role="alert">{err}</p>:!report&&<div role="status"><progress/> {events[0]?.tip==='bitti'?'Rapor alınıyor…':'Sınav analiz ediliyor…'}<p>{latest?.metin||'Yanıtlar toplandığında ilk ortalama burada görünecek.'}</p></div>}
      {last&&<div className="projection">
        <Distribution {...{count,mix,change}}/>
        <section>
          <h2>Seçilen dağılımla ilk tur tahmini</h2>
          {projected.average==null?<p>{projected.missing.join(', ')} seviyesinde tamamlanmış yanıt bulunmadığı için tahmin hesaplanamadı.</p>:
            <output className="estimate" aria-live="polite">{num(projected.average)} / 100</output>}
          <p>Her seviyenin ilk tur ortalaması seçtiğiniz öğrenci sayısıyla ağırlıklandırılır. Dağılımı değiştirmek yeni bir analiz başlatmaz.</p>
        </section>
      </div>}
      {last&&<h2>Sunucunun {last.tur===1?'ilk':'son'} tur sonuçları</h2>}
      {last&&<div className="metrics">
        <section>Tahmini sınıf ortalaması<b>{num(last.ortalama)} / 100</b></section>
        <section>Tahmin aralığı<b>{last.aralik.map(num).join(' – ')}</b></section>
        <section>Geçme oranı<b>{percent(last.gecme_orani)}</b></section>
      </div>}
      {rounds.length>1&&<p>Düzeltme öncesi ortalama <b>{num(rounds[0].ortalama)}</b> ({rounds[0].aralik.map(num).join(' – ')}) · Geçme oranı {percent(rounds[0].gecme_orani)}</p>}
      {report&&<>
        <h2>Başöğretmen değerlendirmesi</h2><p>{report.ozet}</p>
        {done.length>0&&<>
          <h2>İlk tur puan dağılımı</h2>
          <p>{done.length} öğrencinin tüm yanıtları alındı.</p>
          {[0,20,40,60,80].map(min=>{
            const n=done.filter(s=>s.score>=min&&(min===80||s.score<min+20)).length
            return <div className="bin" key={min}><span>{min}–{min===80?100:min+19}</span><meter min="0" max={done.length} value={n}/>{n} kişi</div>
          })}
          <h2>İlk tur seviye ortalamaları</h2>
          {Object.entries(levels).map(([key,label])=>{
            const group=done.filter(s=>s.level===key)
            return group.length>0&&<p key={key}>{label} ({group.length} kişi) · <b>{num(group.reduce((sum,s)=>sum+s.score,0)/group.length)}</b></p>
          })}
        </>}
        <h2>Soru analizi</h2>
        {report.sorular.map(q=>{
          const fix=q.duzeltme
          return <details key={q.id}>
            <summary>{q.id}. soru · {q.durum==='supheli'?'İnceleme gerekli':fix?'Düzeltildi':'Sağlam'} · Doğru yanıt {percent(q.zorluk_p)}</summary>
            <p>Ayırt edicilik {num(q.ayirt_edicilik_d)} · {Object.entries(q.sik_dagilimi).map(([k,v])=>(k==='bos'?'Boş':k)+' '+v).join(' · ')}</p>
            {q.bulgular.map((b,i)=><p key={i}>{b.kim} — {b.aciklama}</p>)}
            {fix?<><h3>İlk hâli</h3><Question q={fix.eski}/><h3>Düzeltilmiş hâli</h3><Question q={fix.yeni}/><p>{fix.aciklama} · Tekrar test {fix.tekrar_test}</p></>:<Question q={exam.sorular.find(s=>s.id===q.id)}/>}
          </details>
        })}
      </>}
      {warnings.length>0&&<details><summary>{warnings.length} analiz uyarısı</summary>{warnings.map((w,i)=><p key={i}>{w.mesaj}</p>)}</details>}
    </main>
  </div>
}
