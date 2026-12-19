import React from 'react'

export function Sunlight(){
  return <div className="sunlight" aria-hidden="true"><i/><i/><i/></div>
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
