import React from 'react'

export function Windows(){
  return <div className="panes" aria-hidden="true">
    {[0,1].map(i=><svg key={i} viewBox="0 0 32 42" shapeRendering="crispEdges">
      <path fill="#55332a" d="M1 0h30v40H1z"/>
      <path fill="#fff1be" d="M2 1h28v38H2z"/>
      <path fill="#75cbe6" d="M4 3h24v33H4z"/>
      <path fill="#fef8d7" d="M5 10h3V8h3V6h6v2h3v2h3v2H5z"/>
      <path fill="#5b9d72" d="M4 19h4v4h4v3h8v-5h4v-4h4v19H4z"/>
      <path fill="#a3d36c" d="M4 27h4v-2h5v4h5v2h4v-5h6v10H4z"/>
      <path fill="#fff3cb" d="M15 2h2v36h-2zM3 17h26v2H3z"/>
      <path fill="#8e593c" d="M0 37h32v5H0z"/>
      <path fill="#ffce82" d="M0 38h32v2H0z"/>
      <g className="curtain">
        <path fill="#fffbde" d="M1 1h11v6h-2v5H8v6H6v5h2v5h2v7H1zM31 1H21v7h2v5h2v6h2v4h-2v6h-2v6h8z"/>
        <path fill="#e9b97c" d="M4 2h2v13H4zM27 2h2v13h-2zM2 21h5v2H2zM26 21h5v2h-5z"/>
      </g>
    </svg>)}
  </div>
}

export function Decorations(){
  return <>
    <svg className="plant" aria-hidden="true" viewBox="0 0 26 32" shapeRendering="crispEdges">
      <path fill="#693f35" d="M5 18h16v6h-2v7H7v-7H5z"/>
      <path fill="#d76d41" d="M6 19h14v4H6zM8 24h10v6H8z"/>
      <path fill="#23624b" d="M12 20v-5H7v-3H4V9H2V4h5v2h3v3h2V3h3V1h4v6h-2v5h3V9h5v5h-3v2h-6v4z"/>
      <path fill="#78b953" d="M3 4h4v2h3v3H6V7H3zM12 3h3V1h4v3h-4v4h-3zM18 12h2V9h5v2h-3v2h-4z"/>
    </svg>

  </>
}

export function Globe(){return (    <svg className="globe" aria-hidden="true" viewBox="0 0 25 27" shapeRendering="crispEdges">
      <path fill="#5d3728" d="M17 1h3v3h3v4h1v7h-2v3h-3v2h-5v4h5v3H6v-3h5v-4H6v-2H3v-3H1v-2h3v2h3v2h10v-2h3V6h-3z"/>
      <path fill="#338fb8" d="M6 1h9v2h3v3h1v6h-2v2h-3v2H7v-2H4v-2H2V5h2V3h2z"/>
      <path fill="#a7cd65" d="M6 2h5v3H8v2H6v2H3V5h2V3h1zM12 7h5v4h-3v3h-2v-4h-2V8h2z"/>
    </svg>
)}
