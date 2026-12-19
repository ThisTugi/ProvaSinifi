import {Decorations,Sunlight,Globe} from './Decor'
import React from 'react'
import {Seat,Teacher} from './Students'
import './arrival.css'

export function Morning({onFile,preview,busy,error}){
  const input=React.useRef(null)
  return <main className="morning">
    <div className="welcome" id="baslangic">
    <section className="room">
      <div className="wall">
        <span className="clock" aria-hidden="true"/>
        <div className="chalk">
          <span className="eraser" aria-hidden="true"/><h1>PROVA SINIFI</h1>
          <input hidden type="file" accept=".pdf,application/pdf" ref={input} onChange={e=>{
            const file=e.target.files[0]
            e.target.value=''
            if(file)onFile(file)
          }}/>
          <button className="create" disabled={busy} onClick={()=>input.current.click()}>
            {busy?'PDF okunuyor…':'Sınavı Yükle'}
          </button>
          {error&&<span className="uploadError" role="alert">{error}</span>}
          <button className="example" disabled={busy} onClick={preview}>Örnek sınıfı gör</button>
        </div>
        <span className="shelf" aria-hidden="true"><Globe/></span>
      </div>
      <div className="floor"><Sunlight/><Decorations/>
      <div className="door"/>
      <Teacher hideLabel/>
      <div className="seats" style={{'--cols':4}} aria-hidden="true">
        {Array.from({length:8},(_,i)=><Seat key={i} empty student={{i}}/>)}
      </div>
      </div>
    </section>
    <a className="aboutLink" href="#hakkinda">Hakkında ↓</a>
    </div>
    <section className="about" id="hakkinda" aria-labelledby="aboutTitle">
      <h2 id="aboutTitle">Prova Sınıfı hakkında</h2>
      <p>Prova Sınıfı, öğretmenlerin çoktan seçmeli sınavlarını öğrencilerine vermeden önce sanal bir sınıfta denemesini sağlar.</p>
      <h3>Sınıfta neler oluyor?</h3>
      <p>Sınavını yükle ve 4 ile 20 arasında öğrenci seç. Temel, orta ve ileri seviyedeki sanal öğrenciler soruları çözerken cevaplarını ve gerekçelerini inceleyebilirsin.</p>
      <p>Başöğretmen, yanlış cevap anahtarı veya birden fazla doğru seçenek gibi sorunları araştırır. Gerekirse soruyu düzeltip yeniden dener. Rapordaki ortalamalar simülasyona dayanır. Gerçek sınıfının sonuçları farklı olabilir.</p>
      <a href="#baslangic">Sınıfa dön ↑</a>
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
