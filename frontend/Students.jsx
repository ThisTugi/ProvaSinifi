import React from 'react'

const traits='Yaramaz Çalışkan Sessiz Meraklı Hayalperest Aceleci Titiz Neşeli Dalgın Sorgulayıcı Sabırlı Şakacı Düşünceli Çekingen Konuşkan Dikkatli Heyecanlı Sakin İnatçı Girişken'.split(' ')
const names='Efe Ada Can Defne Arda İpek Deniz Duru Tuna Naz Mert Asya Ali Su Cem Ece Alp Ela Kerem Nil'.split(' ')

export function Portrait({i}) {
  const n=i%5, hair=['#302d38','#673d30','#242f34','#a34a29','#503535'][n]
  const shirt=['#ff8555','#ffcd53','#8cbfea','#bf9fea','#8ddbb6'][n]
  const skin=['#ffbe86','#d68c59','#ffd0a5'][i%3]
  return <svg viewBox="0 0 140 136" aria-hidden="true" stroke="#222e31" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" fill={hair}>
    {i%2===1 && <><circle cx="70" cy="76" r="48"/><circle cx="90" cy="25" r="22"/></>}
    <path fill={shirt} d="M18 134Q20 96 70 96T122 134Z"/>
    <g transform={'rotate('+[-9,4,0,8,-4][n]+' 70 70)'}>
      <path fill={skin} d="M30 60C11 53 12 84 32 82C41 119 99 119 108 82C128 84 129 53 110 60V46H30Z"/>
      {n===0?<path d="M28 67Q6 38 29 29L19 17L49 20L57 5L69 17Q128 0 111 68L98 40L77 49L80 37L42 52Z"/>:
      <path d="M28 67Q9 15 66 13Q120 9 111 67L95 41Q84 53 47 53L52 41Z"/>}
      {[52,88].map(x=><g key={x}>
        {n===1 && <circle cx={x} cy="70" r="16" fill="#ffffff50"/>}
        {n===0&&x===88 || n===3 ? <path d={'M'+(x-5)+' 70q5 -7 10 0'} fill="none"/>:<ellipse cx={x} cy="70" rx="2" ry="4"/>}
        <ellipse cx={x-5} cy="82" rx="7" ry="4" stroke="none" fill="#f08063"/>
      </g>)}
      {n===1&&<path d="M68 68h4"/>}
      <path d={n===2?'M66 89h8':'M59 87q11 17 22 0Z'} fill="white"/>
      {n===2&&<path d="M27 64C11 0 129 -2 113 64M23 57h9v26h-9q-13 -13 0 -26M117 57h-9v26h9q13 -13 0 -26" fill={shirt}/>}
    </g>
    <path d="M41 122l-2 11M99 122l2 11"/>
    <path fill="#fffdf2" d="M17 135l18 -13l35 3l35 -3l18 13Z"/>
    <path fill="#ffcf45" d="M93 130l17 -31l6 4l-20 29Z"/>
    <ellipse fill={skin} cx="103" cy="128" rx="11" ry="6"/>
  </svg>
}

export function Desk({i,answer}) {
  return <article className="desk" style={{animationDelay:i*75+'ms'}}>
    {answer&&<output key={answer.soru} title={answer.gerekce}>S{answer.soru} · {answer.cevap||'Boş'}</output>}
    <Portrait i={i}/>
    <div><b>{names[i]}</b><small>{traits[i]}</small></div>
  </article>
}
