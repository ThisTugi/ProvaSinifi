import {parse} from './parse.js'
import {imageBoxes,markers,assign} from './figures.js'
import {getDocument, GlobalWorkerOptions, OPS} from 'pdfjs-dist'
import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
GlobalWorkerOptions.workerSrc = worker + '?v=2'

const MAX_WIDTH=800, MAX_CHARS=340000 // API sınırı 350.000 karakter (~250 KB)

// Sayfayı canvas'a çizer, resmin bölgesini keser ve JPEG data URL döndürür.
async function crop(page,box){
  const pad=4
  const [x0,y0,x1,y1]=[box[0]-pad,box[1]-pad,box[2]+pad,box[3]+pad]
  const viewport=page.getViewport({scale:Math.min(3,MAX_WIDTH/(x1-x0))})
  const sheet=document.createElement('canvas')
  sheet.width=Math.ceil(viewport.width);sheet.height=Math.ceil(viewport.height)
  await page.render({canvas:sheet,canvasContext:sheet.getContext('2d'),viewport}).promise
  const [ax,ay,bx,by]=viewport.convertToViewportRectangle([x0,y0,x1,y1])
  const left=Math.max(0,Math.min(ax,bx)), top=Math.max(0,Math.min(ay,by))
  const width=Math.min(sheet.width-left,Math.abs(bx-ax)), height=Math.min(sheet.height-top,Math.abs(by-ay))
  if(width<1||height<1)return null
  let scale=Math.min(1,MAX_WIDTH/width)
  for(const quality of [0.8,0.6,0.45,0.45,0.45]){
    const out=document.createElement('canvas')
    out.width=Math.round(width*scale);out.height=Math.round(height*scale)
    const ctx=out.getContext('2d')
    ctx.fillStyle='#fff';ctx.fillRect(0,0,out.width,out.height)
    ctx.drawImage(sheet,left,top,width,height,0,0,out.width,out.height)
    const url=out.toDataURL('image/jpeg',quality)
    if(url.length<=MAX_CHARS)return url
    if(quality===0.45)scale*=0.75
  }
  return null
}

export async function read(file) {
  const task=getDocument({data:await file.arrayBuffer(),isEvalSupported:false})
  try {
    const doc=await task.promise
    const pages=[]
    let text=''
    for(let n=1;n<=doc.numPages;n++){
      const page=await doc.getPage(n)
      const {items}=await page.getTextContent()
      pages.push({page,items})
      text+=' '+items.map(item=>item.str).join(' ')
    }
    const sorular=parse(text)
    // Görseller isteğe bağlı: çıkarılamazsa sınav yine de metinle yüklenir.
    try{
      const ids=sorular.map(q=>q.id)
      const marks=[], boxes=[]
      for(const [i,{page,items}] of pages.entries()){
        const found=markers(items,ids.filter(id=>!marks.some(m=>m.id===id)),i+1)
        marks.push(...found)
        for(const box of imageBoxes(await page.getOperatorList(),OPS))boxes.push({page:i+1,box})
      }
      for(const [id,{page,box}] of assign(boxes,marks)){
        const gorsel=await crop(pages[page-1].page,box)
        if(gorsel)sorular.find(q=>q.id===id).gorsel=gorsel
      }
    }catch(e){console.warn('PDF görselleri okunamadı:',e)}
    return {baslik:file.name.replace(/\.pdf$/i,'').slice(0,200),sorular}
  } finally {await task.destroy()}
}
