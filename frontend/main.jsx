import {total} from './levels'
import React,{useState,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import '@fontsource-variable/manrope'
import './style.css'
import {Academic} from './Academic'
import Results from './Results'
import {api} from './api'
import sample from './example.json'

function App(){
  const [step,go]=useState(0), [exam,set]=useState(null), [baseCount,setCount]=useState(10)
  const [mix,change]=useState(null)
  const count=mix?total(mix):baseCount
  const [runCount,setRunCount]=useState(10)
  function size(n){setCount(n);change(null)}
  const [busy,wait]=useState(false), [err,error]=useState(''), [run,start]=useState(null)
  const [events,log]=useState([]), [complete,finish]=useState(false)
  useEffect(()=>{window.scrollTo(0,0);error('')},[step])
  useEffect(()=>{
    if(!run)return
    let active=true
    const close=api.stream(run,e=>{
      if(!active)return
      if(e.tip==='basladi'||e.tip==='ogrenci_cevapladi')log(old=>[e,...old])
      if(['istatistik','duzeltildi','bitti'].includes(e.tip)||e.son){
        active=false
        close()
        if(e.tip==='hata')error(e.mesaj)
        finish(true)
      }
    })
    return ()=>{active=false;close()}
  },[run])
  async function perform(task){
    wait(true);error('')
    try{await task()}catch(e){error(e.message==='Failed to fetch'?'Sunucuya ulaşılamadı.':e.message)}finally{wait(false)}
  }
  function upload(data){
    set({...data,missing:data.sorular.filter(q=>!q.anahtar).map(q=>q.id)})
    go(1)
  }
  function analyze(){
    perform(async()=>{
      const id=await api.start({baslik:exam.baslik,sorular:exam.sorular},count)
      setRunCount(count);log([]);finish(false);start(id);go(2)
    })
  }
  if(step===2)return <Results {...{exam,runCount,events,complete,err,mix}} back={()=>{start(null);go(1)}}/>
  return <Academic {...{exam,set,count,size,step,go,busy,analyze,mix,change}} error={err}
    onFile={file=>perform(async()=>upload(await (await import('./pdf')).read(file)))}
    preview={()=>{set(sample);size(10);go(1)}}/>
}
createRoot(document.getElementById('root')).render(<App/>)
