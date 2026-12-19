import React,{useLayoutEffect,useRef} from 'react'

import {levels} from './levels'
export const names='Efe Ada Can Defne Arda İpek Deniz Duru Tuna Naz Mert Asya Ali Su Cem Ece Alp Ela Kerem Nil'.split(' ')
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
    <g className="instructor"><path fill="#362637" d="M4 23V17H6V15H8V14H14V15H16V17H18V23Z"/>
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
    </g><path fill="#874b31" d="M0 19H22V23H0Z"/>
    <path fill="#ffc36e" d="M1 19H21V22H1Z"/>
    <path fill="#fff6de" d="M7 19H15V22H7Z"/>
    <path className="hands" fill={skin} d="M4 18H8V21H4ZM14 18H18V21H14Z"/>
    <path fill="#673833" d="M13 21h1v-2h1v-2h1v-2h-1v1h-1v2h-1z"/>
  </svg>
}


export function Teacher(){
  return <div className="teacher"><Pixel teacher i={20}/><b>Öğretmen</b></div>
}

export function Seat({student,selected,onSelect,running,speaking,empty,arriving,line,delay}){
  const {i,level}=student
  const hair=['#482e2c','#8d4023','#283147','#563537','#b87030'][i%5]
  const skin=['#ffbd88','#d68e61','#efac75'][i%3]
  const shirt=['#df5840','#20897a','#497bb5','#955ba1','#eca637'][i%5]
  return <button disabled={empty} style={{"--delay":delay+"ms"}} className={'seat '+(empty?'vacant ':arriving?'arriving ':' ')+(running?'active ':'')+(speaking?'speaking':'')} onClick={onSelect} aria-pressed={selected}>
    <svg viewBox="0 0 44 35" shapeRendering="crispEdges" aria-hidden="true">
      <path fill="#8b503f66" d="M4 5h40v16H32v14H14V21H4z"/>
      <path fill="#512f28" d="M1 1h41v18H1z"/>
      <path fill="#ab623e" d="M2 2h39v16H2z"/>
      <path fill="#edac59" d="M3 2h37v13H3z"/>
      <path fill="#ffd988" d="M3 2h37v2H3z"/>
      <path fill="#fff5ce" d="M15 3h12v11H15z"/>
      <path stroke="#ab9a81" d="M17 5h8m-8 2h6m-6 2h8"/>
      <path fill={shirt} d="M5 6h6v4H5z"/>
      <path fill="#533338" d="M12 20h20v13H12z"/>
      <path fill="#aa6946" d="M13 21h18v10H13z"/>
      <g className="pupil"><path fill="#382635" d="M10 12h5v4h13v-4h6v11h-4v5H14v-5h-4z"/>
      <path fill={shirt} d="M11 14h3v4h16v-4h3v8h-4v5H15v-5h-4z"/>
      <path fill={skin} d="M11 10h4v5h-4zM29 10h4v5h-4z"/>
      <path fill="#433445" d="M26 7h2v2h2v2h-2V9h-2z"/>
      <g className="head">
        <path fill="#342432" d="M14 13h2v-2h3v-1h7v1h2v2h2v9h-2v2h-3v1h-6v-1h-3v-2h-2z"/>
        <path fill={hair} d="M15 14h2v-2h10v2h2v7h-2v2H17v-2h-2z"/>
        <path fill="#fff2ce55" d="M17 14h3v-1h4v1h-3v1h-4z"/>
        {i%3===1&&<path fill={hair} stroke="#382630" d="M19 21h6v5h-6z"/>}
        {i%3===2&&<path fill="none" stroke={shirt} strokeWidth="2" d="M14 19v-4h2v-3h12v3h2v4"/>}
      </g>
      </g><path fill="#582f29" d="M12 28h20v4H12z"/>
      <path fill="#e8974d" d="M13 29h18v2H13z"/>
    </svg>
    {!empty&&<span>{names[i]} <small className={level}>{levels[level]}</small></span>}
    {arriving&&<Walker hair={hair} skin={skin} shirt={shirt}/>}
    {line&&<em className="whisper">{line}</em>}
    {speaking&&<i>•••</i>}
  </button>
}

export function Walker({hair,shirt,skin}){
  const ref=useRef(null)
  useLayoutEffect(()=>{
    const el=ref.current
    const room=el.closest('.room')
    const update=()=>{
      const door=room.querySelector('.door').getBoundingClientRect()
      const target=el.parentElement.getBoundingClientRect()
      el.style.setProperty('--dx',door.left-target.left-target.width/2+'px')
      el.style.setProperty('--dy',door.top+door.height/2-target.top-target.height/2+'px')
      el.style.setProperty('--aisle',target.height/2+8+'px')
    }
    update()
    const observer=new ResizeObserver(update)
    observer.observe(room)
    return ()=>observer.disconnect()
  },[])
  return <div className="walker" ref={ref} aria-hidden="true">
    <svg viewBox="0 0 16 22" shapeRendering="crispEdges">
      <path fill="#473334" d="M3 12h10v7h-2v2H9v-3H7v3H4v-4H3z"/>
      <path fill={shirt} d="M2 10h12v6H2z"/>
      <path fill={skin} d="M1 14h2v3H1zM13 14h2v3h-2zM3 4h10v7H3z"/>
      <path fill={hair} d="M2 3h2V1h8v2h2v5h-2V5H9v1H4v2H2z"/>
      <path fill="#342332" d="M5 7h1v2H5zM10 7h1v2h-1z"/>
    </svg>
  </div>
}


