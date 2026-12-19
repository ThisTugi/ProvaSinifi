import React,{useEffect,useState} from 'react'
import {BookOpen} from 'lucide-react'
import './splash.css'

// Sayfa ilk yüklendiğinde bir kez oynar: lacivert perde, çizilen kitap, sonra perde yukarı kalkar.
export default function Splash(){
  const [open,setOpen]=useState(true)
  useEffect(()=>{
    const root=document.documentElement
    root.classList.add('opening')
    const hide=setTimeout(()=>setOpen(false),2700)
    const settle=setTimeout(()=>root.classList.remove('opening'),3800)
    return ()=>{clearTimeout(hide);clearTimeout(settle);root.classList.remove('opening')}
  },[])
  if(!open)return null
  return <div className="splash" aria-hidden="true">
    <BookOpen strokeWidth={1.25}/>
    <b>Prova Sınıfı</b>
    <i/>
    <p>Sınavınızı öğrencilerden önce deneyin.</p>
  </div>
}
