import React,{useState,useEffect} from 'react'
import {Teacher,Seat,names} from './Students'
import {levels,firstRound} from './levels'
import './room.css'

export default function Room({count,exam,events,running}){
  const students=firstRound(count,exam,events)
  const [selected,select]=useState(null)
  const [speaker,talk]=useState(null)
  const last=events.find(e=>e.tip==='ogrenci_cevapladi'&&e.gerekce&&students.some(s=>s.ad===e.ogrenci))
  useEffect(()=>{
    if(!running||!last){talk(null);return}
    talk(last)
    const timer=setTimeout(()=>talk(null),5500)
    return ()=>clearTimeout(timer)
  },[last,running])
  const active=students.find(s=>s.ad===speaker?.ogrenci)
  const person=students[selected]
  const decisions=events.filter(e=>e.tip==='karar'||e.tip==='duzeltildi')
  const cols=count<=4?4:count<=6?3:count<=8?4:5
  return <div className="classroom">
    <div className="room">
      <div className="wall">
        <span className="clock" aria-hidden="true"/>
        <div className="chalk"><span>Sessiz lütfen!</span><div>Konuşanlar<small>{active?names[active.i]:'—'}</small></div></div>
        <span className="shelf" aria-hidden="true"/>
      </div>
      <div className="windows" aria-hidden="true">{[1,2,3].map(i=><i key={i}/>)}</div>
      <Teacher/>
      <div className="seats" style={{'--cols':cols}}>
        {students.map(s=><Seat key={s.ad} student={s} selected={selected===s.i}
          onSelect={()=>select(selected===s.i?null:s.i)} running={running} speaking={s===active}/>)}
      </div>
      {active&&<div className="speech" role="status"><b>{names[active.i]} · Soru {speaker.soru}</b> {speaker.gerekce}</div>}
    </div>
    <div className="side">
      <section className="paper scores">
        <b>Seviye sonuçları</b><small>İlk tur · 100 üzerinden ortalama</small>
        {Object.entries(levels).map(([key,label])=>{
          const group=students.filter(s=>s.level===key)
          const done=group.filter(s=>s.score!==null)
          if(!group.length)return null
          return <details key={key}>
            <summary><span className={key}>{label}</span> {done.length}/{group.length} kişi
              <b>{done.length?(done.reduce((a,s)=>a+s.score,0)/done.length).toLocaleString('tr',{maximumFractionDigits:1}):'—'}</b>
            </summary>
            {group.map(s=><button key={s.ad} onClick={()=>select(s.i)}>{names[s.i]} · {s.score===null?'—':Math.round(s.score)+' puan'}</button>)}
          </details>
        })}
        <small>Yalnız tüm cevapları gelen öğrenciler dahil.</small>
      </section>
      {person&&<section className="paper studentInfo">
        <button onClick={()=>select(null)}>{names[person.i]} · {levels[person.level]} ×</button>
        <small>{person.correct} doğru · {person.answers.filter(Boolean).length}/{person.answers.length} cevap</small>
        {person.answers.map((a,j)=>a&&<p key={j}>S{a.soru} · {a.cevap??'Boş'} {a.gerekce}</p>)}
      </section>}
      <aside className="paper"><b>Başöğretmen</b>
        {!decisions.length&&<p>{running?'Kararlar bekleniyor…':'Öğrenciye tıklayarak ilk tur cevaplarını inceleyebilirsin.'}</p>}
        {decisions.map((e,i)=><p key={i}>{e.metin||e.aciklama}</p>)}
      </aside>
    </div>
  </div>
}
