import React from 'react'
import {Minus,Plus} from 'lucide-react'
import {levels,defaults,adjust} from './levels'
import './distribution.css'

export default function Distribution({count,mix,change,busy}){
  const values=mix??defaults(count)
  return <section className="mix">
    <h2>Seviye dağılımı</h2>
    <div className="distribution">{Object.keys(levels).map(key=>
      <i key={key} style={{width:values[key]/count*100+'%'}}/>)}</div>
    {Object.entries(levels).map(([key,label])=>
      <div className="group" key={key}>
        <i/>{label}
        <div className="adjust">
          <button aria-label={label+' azalt'} disabled={busy||!values[key]} onClick={()=>change(adjust(values,key,-1))}><Minus/></button>
          <output>{values[key]}</output>
          <button aria-label={label+' artır'} disabled={busy||values[key]===count} onClick={()=>change(adjust(values,key,1))}><Plus/></button>
        </div>
      </div>)}
    <p>Toplam {count} öğrenci sabit kalır. Seçiminiz ilk tur tahminini değiştirir. Sunucu kendi dağılımıyla çalışır.</p>
    <button className="resetMix" disabled={busy||!mix} onClick={()=>change(null)}>Varsayılana dön</button>
  </section>
}
