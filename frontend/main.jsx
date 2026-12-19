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
  const [events,log]=useState([]), [report,show]=useState(null)
  useEffect(()=>{window.scrollTo(0,0);error('')},[step])
  useEffect(()=>{
    if(!run)return
    let active=true,timer
    async function load(){
      try{
        const r=await api.report(run)
        if(!active)return
        if(r.durum==='calisiyor'){timer=setTimeout(load,2000);return}
        if(!r.turlar?.length)throw Error(r.mesaj||'Rapor alınamadı.')
        show(r)
      }catch(e){if(active)error(e.message)}
    }
    const close=api.stream(run,e=>{
      if(!active)return
      log(old=>[e,...old])
      if(e.tip==='hata'&&e.son){close();error(e.mesaj)}
      if(e.tip==='bitti'){close();load()}
    })
    return ()=>{active=false;clearTimeout(timer);close()}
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
      setRunCount(count);log([]);show(null);start(id);go(2)
    })
  }
  if(step===2)return <Results {...{exam,count,runCount,events,report,err,mix,change}} back={()=>{start(null);go(1)}}/>
  return <Academic {...{exam,set,count,size,step,go,busy,analyze,mix,change}} error={err}
    onFile={file=>perform(async()=>upload(await (await import('./pdf')).read(file)))}
    preview={()=>{set(sample);size(10);go(1)}}/>
}
createRoot(document.getElementById('root')).render(<App/>)
