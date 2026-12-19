import React from 'react'
import {Minus,Plus} from 'lucide-react'
import {levels,defaults,adjust} from './levels'
import './distribution.css'

export default function Distribution({count,mix,change,busy}){
  const values=mix??defaults(count)
  return <section className="mix">
    <h2>Seviye dağılımı</h2>
    {Object.entries(levels).map(([key,label])=>
      <div className="group" key={key}>
        <div className="levelLabel">{label}<div className="scale" aria-hidden="true"><i style={{width:values[key]*5+'%'}}/></div></div>
        <div className="adjust">
          <button aria-label={label+' azalt'} disabled={busy||count<=4||!values[key]} onClick={()=>change(adjust(values,key,-1))}><Minus/></button>
          <output>{values[key]}</output>
          <button aria-label={label+' artır'} disabled={busy||count>=20} onClick={()=>change(adjust(values,key,1))}><Plus/></button>
        </div>
      </div>)}
    <p aria-live="polite">Toplam {count} öğrenci · 4–20 kişi</p>
    <p>Sunucu seviyeleri otomatik atar. Dağılımı değiştirirseniz sonuçlarda seçiminize göre ağırlıklı bir tahmin de görürsünüz.</p>
    <button className="resetMix" disabled={busy||!mix} onClick={()=>change(null)}>Varsayılana dön</button>
  </section>
}
