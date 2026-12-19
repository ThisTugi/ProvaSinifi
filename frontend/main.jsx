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
  const [events,log]=useState([]), [report,setReport]=useState(null)
  useEffect(()=>{window.scrollTo(0,0);error('')},[step])
  useEffect(()=>{
    if(!run)return
    let active=true, ended=false
    const close=api.stream(run,e=>{
      if(!active||ended)return
      log(old=>[e,...old])
      if(e.tip==='bitti'||(e.tip==='hata'&&e.son===true)){
        ended=true
        close()
        if(e.tip==='hata')error(e.mesaj)
        else api.report(run).then(data=>{
          if(active)setReport(data)
        }).catch(err=>{if(active)error('Rapor alınamadı. '+err.message)})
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
  function begin(id,n){
    setRunCount(n);log([]);setReport(null);start(id);go(2)
  }
  function replay(){
    perform(async()=>{
      const {sinav_id,calisma_id}=await api.replay()
      const data=await api.exam(sinav_id)
      set(data);change(null);begin(calisma_id,0)
    })
  }
  function analyze(){
    perform(async()=>{
      const id=await api.start({baslik:exam.baslik,sorular:exam.sorular},count)
      begin(id,count)
    })
  }
  if(step===2)return <Results {...{exam,runCount,events,report,err,mix}} back={()=>{start(null);go(runCount?1:0)}}/>
  return <Academic {...{exam,set,count,size,step,go,busy,analyze,mix,change,replay}} error={err}
    onFile={file=>perform(async()=>upload(await (await import('./pdf')).read(file)))}
    preview={()=>{set(sample);size(10);go(1)}}/>
}
createRoot(document.getElementById('root')).render(<App/>)
