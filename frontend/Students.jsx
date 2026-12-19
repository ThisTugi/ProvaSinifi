import React from 'react'

const traits='Yaramaz Çalışkan Sessiz Meraklı Hayalperest Aceleci Titiz Neşeli Dalgın Sorgulayıcı Sabırlı Şakacı Düşünceli Çekingen Konuşkan Dikkatli Heyecanlı Sakin İnatçı Girişken'.split(' ')
const names='Efe Ada Can Defne Arda İpek Deniz Duru Tuna Naz Mert Asya Ali Su Cem Ece Alp Ela Kerem Nil'.split(' ')
const hairStyles=[
  'M4 9V4H6V2H8V3H11V1H13V3H17V5H19V10H16V7H13V8H10V6H8V9Z',
  'M3 15V5H5V3H8V2H15V3H18V5H19V15H16V8H14V6H12V8H6V15Z',
  'M4 10V4H6V2H16V4H18V10H16V8H6V10Z',
  'M3 12V5H5V3H8V2H14V3H17V5H19V12H16V7H13V6H11V7H9V8H6V12Z'
]
function Pixel({i,teacher}){
  const hair=teacher?'#61555a':['#4b3135','#9d4831','#293046','#522d29','#c88030'][i%5]
  const skin=['#ffbf86','#e49a69','#ffcf99'][i%3]
  const shirt=teacher?'#344460':['#cf5336','#238179','#4983c0','#a36091','#eca637'][i%5]
  return <svg viewBox="0 0 22 23" shapeRendering="crispEdges" aria-hidden="true">
    <path fill="#362637" d="M4 23V17H6V15H8V14H14V15H16V17H18V23Z"/>
    <path fill={shirt} d="M5 23V17H8V16H14V17H17V23Z"/>
    <path fill="#fff6d3" d="M8 16H14V17H13V18H12V19H10V18H9V17H8Z"/>
    <g className="head">
      <path fill="#332437" d="M4 6H18V9H19V13H17V15H15V16H7V15H5V13H3V9H4Z"/>
      <path fill={skin} d="M6 5H16V10H18V12H16V14H14V15H8V14H6V12H4V10H6Z"/>
      <path fill={hair} d={hairStyles[i%4]}/>
      <path fill="#312335" d="M8 9h1v2H8zM13 9h1v2h-1zM10 13h2v1h-2z"/>
      <path fill="#ed8461" d="M6 11h2v1H6zM14 11h2v1h-2z"/>
      {(teacher||i%4===1)&&<path fill="none" stroke="#322739" d="M5.5 8.5h5v3h-5zM11.5 8.5h5v3h-5zM10 9.5h2"/>}
      {!teacher&&i%4===2&&<path fill="#ebae33" d="M3 8h2v5H3zM17 8h2v5h-2zM4 4h1V3h1V2h10v1h1v1h1v1h-2V4H6v1H4z"/>}
      {teacher&&<path fill="#665453" d="M8 12h6v1H8z"/>}
    </g>
    <path fill="#874b31" d="M0 19H22V23H0Z"/>
    <path fill="#ffc36e" d="M1 19H21V22H1Z"/>
    <path fill="#fff6de" d="M7 19H15V22H7Z"/>
    <path fill={skin} d="M4 18H8V21H4ZM14 18H18V21H14Z"/>
    <path fill="#673833" d="M13 21h1v-2h1v-2h1v-2h-1v1h-1v2h-1z"/>
  </svg>
}

export function Desk({i,teacher=false,answer,running}){
  const [talk,speak]=React.useState(false)
  React.useEffect(()=>{
    if(!answer)return
    speak(true)
    const timer=setTimeout(()=>speak(false),4500)
    return ()=>clearTimeout(timer)
  },[answer])
  return <article className={'desk '+(teacher?'teacher':'')+(running?' active':'')} style={{animationDelay:i*45+'ms'}}>
    {talk&&<output title={answer.gerekce}>{answer.gerekce||('S'+answer.soru+' · '+(answer.cevap||'Boş'))}</output>}
    <Pixel i={i} teacher={teacher}/>
    <div><b>{teacher?'Öğretmen':names[i]}</b>{!teacher&&<small>{traits[i]}</small>}</div>
  </article>
}
