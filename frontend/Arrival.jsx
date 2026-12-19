import {Decorations,Windows,Globe} from './Decor'
import React from 'react'
import {Seat,Teacher} from './Students'
import './arrival.css'

export function Morning({create,preview}){
  return <main className="morning">
    <section className="room">
      <div className="wall">
        <span className="clock" aria-hidden="true"/>
        <div className="chalk">
          <span className="eraser" aria-hidden="true"/><h1>PROVA SINIFI</h1>
          <button className="create" onClick={create}>Sınav Oluştur</button>
          <button className="example" onClick={preview}>Örnek sınıfı gör</button>
        </div>
        <span className="shelf" aria-hidden="true"><Globe/></span>
      </div>
      <div className="floor"><Windows/><Decorations/>
      <div className="door"/>
      <Teacher hideLabel/>
      <div className="seats" style={{'--cols':4}} aria-hidden="true">
        {Array.from({length:8},(_,i)=><Seat key={i} empty student={{i}}/>)}
      </div>
      </div>
    </section>
  </main>
}

// Arrival chatter belongs to the scene only. It never enters the SSE log.
export function chatter(students){
  const advanced=students.filter(s=>s.level==='guclu')
  const middle=students.filter(s=>s.level==='orta')
  const basic=students.filter(s=>s.level==='zayif')
  const lines=[
    [middle[0]??basic[0],'Yine mi sınav?'],
    [advanced[0],'Prova bu, rahat ol!'],
    [basic.at(-1),'Kopya verecek var mı?'],
    [advanced[1],'Yok, çıkışta anlatırım!']
  ]
  return lines.filter(([student])=>student).map(([student,text])=>({i:student.i,text}))
}



