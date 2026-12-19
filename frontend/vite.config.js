import {defineConfig,loadEnv} from 'vite'

export default defineConfig(({mode})=>{
  const env=loadEnv(mode,process.cwd(),'PROVA_')
  const target=env.PROVA_API_TARGET||'http://127.0.0.1:8000'
  return {server:{proxy:{'/api/':{
    target,changeOrigin:true,secure:true,
    configure(proxy){
      proxy.on('proxyReq',(req,source)=>{
        if(!source.url.endsWith('/akis'))req.setTimeout(20000,()=>req.destroy())
      })
    }
  }}}}
})
