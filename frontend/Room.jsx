import {Sunlight} from './Decor'
import {chatter} from './Arrival'
import React,{useState,useEffect} from 'react'
import {Teacher,Seat,names} from './Students'
import {levels,firstRound} from './levels'
import {tidy} from './names'
import './room.css'

export function Decisions({events,running}){
  const decisions=events.filter(e=>e.tip==='karar'||e.tip==='duzeltildi')
  const line=e=>tidy(e.tip==='karar'?e.metin:e.soru+'. soru düzeltildi. '+e.aciklama)
  return <aside className="decisionLog">
    <b>Başöğretmen · {running?'Canlı':'Karar geçmişi'}</b>
    {running&&<p aria-live="polite">{decisions.length?line(decisions[0]):'Kararlar bekleniyor…'}</p>}
    {decisions.length>0&&<details><summary>Tüm kararlar ({decisions.length})</summary>
      {decisions.map((e,i)=><p key={decisions.length-i}>{line(e)}</p>)}
    </details>}
  </aside>
}

export default function Room({count,exam,events,running,started}){
  const students=firstRound(count,exam,events)
  const [elapsed,tick]=useState(0)
  const stagger=Math.min(480,4200/students.length)
  const firstEntry=500
  const lastEntry=firstEntry+(students.length-1)*stagger
  const duration=lastEntry+2000
  const doorOpen=!started&&elapsed>=100&&elapsed<lastEntry+700
  const arriving=!started&&elapsed<duration
  useEffect(()=>{
    if(started||matchMedia('(prefers-reduced-motion: reduce)').matches){tick(Infinity);return}
    const start=performance.now()
    const timer=setInterval(()=>{
      const ms=performance.now()-start
      tick(ms)
      if(ms>duration+8000)clearInterval(timer)
    },100)
    return ()=>clearInterval(timer)
  },[started,duration])
  let nextLine=0
  const chat=!started&&chatter(students).find(({i})=>{
    const at=Math.max(firstEntry+1960+i*stagger,nextLine)
    nextLine=at+1800
    const time=elapsed-at
    return time>=0&&time<1700
  })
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
  const speakingIndex=active?.i??chat?.i
  const talker=students.findLast(s=>s.level==='zayif')
  const person=students[selected]
  const cols=count<=4?4:count<=6?3:count<=8?4:5
  return <div className="classroom">
    <div className="room">
      <div className="wall">
        <span className="clock" aria-hidden="true"/>
        <div className="chalk"><span>Sessiz lütfen!</span><div>Konuşanlar<small className="talkers">{talker&&<span className={talker.i===speakingIndex?"current":""}>{names[talker.i]}</span>}</small></div></div>
        <span className="shelf" aria-hidden="true"/>
      </div>
      <Sunlight/>
      <div className={doorOpen?"door open":"door"} aria-hidden="true"><i/></div><Teacher/>
      <div className="seats" style={{'--cols':cols}}>
        {students.map(s=><Seat key={s.ad} student={s} line={chat?.i===s.i?chat.text:null} arriving={arriving} delay={firstEntry+stagger*s.i} selected={selected===s.i}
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
      <Decisions events={events} running={running}/>
    </div>
  </div>
}
