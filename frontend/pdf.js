import {getDocument, GlobalWorkerOptions} from 'pdfjs-dist'
import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
GlobalWorkerOptions.workerSrc = worker

export function parse(text) {
  const sorular = []
  for (const block of text.split(/(?:^|\s)(?:Soru\s*)?\d{1,2}[.)]\s+/i).slice(1)) {
    const [metin,...parts] = block.split(/\s+([A-F])[.)]\s*/)
    if (!metin.trim() || parts.length < 4) continue
    const siklar = {}
    for(let i=0;i<parts.length;i+=2) siklar[parts[i]]=parts[i+1].trim()
    sorular.push({id:sorular.length+1,metin:metin.trim(),siklar,anahtar:''})
  }
  if (!sorular.length || sorular.length>30) throw Error('1–30 numaralı soru ve A) B) biçiminde seçenekler içeren metin tabanlı PDF seçin.')
  return sorular
}

export async function read(file) {
  const task=getDocument({data:await file.arrayBuffer(),isEvalSupported:false})
  try {
    const doc=await task.promise
    let text=''
    for(let n=1;n<=doc.numPages;n++){
      const page=await doc.getPage(n)
      text+=' '+(await page.getTextContent()).items.map(item=>item.str).join(' ')
    }
    return {baslik:file.name.replace(/\.pdf$/i,''),sorular:parse(text.split(/cevap anahtarı/i)[0])}
  } finally {await task.destroy()}
}
