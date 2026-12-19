import React from 'react'
import {tidy} from './names'

const labels={bekliyor:'Bekliyor',supheli:'Şüpheli',duzeltiliyor:'Düzeltiliyor',saglam:'Sağlam'}

// Yalnız görsel data URL'leri gösterilir; başka adres çizilmez.
export function Figure({q}){
  return /^data:image\/(jpeg|png|webp);base64,/.test(q.gorsel??'')?
    <img className="figure" src={q.gorsel} alt={q.id+'. sorunun görseli'}/>:null
}

export function Question({q,other}){
  const value=(v,previous)=>other&&v!==previous?<mark>{v}</mark>:v
  const keys=new Set([...Object.keys(q.siklar),...Object.keys(other?.siklar??{})])
  return <div className="examText">
    <p>{value(q.metin,other?.metin)}</p>
    <Figure q={q}/>
    {[...keys].sort().map(k=><div key={k}>{k}) {value(q.siklar[k]??'—',other?.siklar[k]??'—')}</div>)}
    <strong>Doğru cevap {value(q.anahtar,other?.anahtar)}</strong>
  </div>
}

function Revision({fix}){
  const {eski,yeni,aciklama}=fix
  const changes=[]
  if(eski.metin!==yeni.metin)changes.push('Soru metni')
  for(const k of new Set([...Object.keys(eski.siklar),...Object.keys(yeni.siklar)])){
    if(eski.siklar[k]!==yeni.siklar[k])changes.push(k+' seçeneği')
  }
  if(eski.anahtar!==yeni.anahtar)changes.push('Anahtar '+eski.anahtar+' → '+yeni.anahtar)
  return <section className="revision">
    <h3>{changes.join(' · ')||'İnceleme'}</h3>
    <div className="comparison">
      <div><b>Önce</b><Question q={eski} other={yeni}/></div>
      <div><b>Sonra</b><Question q={yeni} other={eski}/></div>
    </div>
    <p>{tidy(aciklama)}</p>
  </section>
}

export default function Analysis({item,answers}){
  const {question:q,status,flagged,reasons,fixes,retest}=item
  const correct=answers.filter(a=>a===q.anahtar).length
  return <article className="analysis" data-question={q.id}>
    <div className="analysisTitle">
      <strong>{q.id}. soru</strong>
      {flagged&&status!=='supheli'&&<span className="supheli">Şüpheli</span>}
      {!!fixes.length&&<span className="fixed">Düzeltildi</span>}
      <span className={status}>{labels[status]}</span>
    </div>
    {!!reasons.length&&<p>{reasons.join(' · ')}</p>}
    {fixes.map((fix,i)=><Revision key={i} fix={fix}/>)}
    {retest&&<small>Yeniden kontrol sonucu · {tidy(retest)}</small>}
    <details>
      <summary>İlk yanıtlar{answers.length>0&&' · '+correct+'/'+answers.length+' doğru'}</summary>
      <p>{q.metin}</p>
      <Figure q={q}/>
      {Object.entries(q.siklar).map(([k,v])=><p key={k}>{k}) {v} · {answers.filter(a=>a===k).length} öğrenci {k===q.anahtar&&<b>✓ Doğru cevap</b>}</p>)}
      <p>Boş · {answers.filter(a=>!a).length} öğrenci</p>
    </details>
  </article>
}
