import {parse} from './parse.js'
import {getDocument, GlobalWorkerOptions} from 'pdfjs-dist'
import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
GlobalWorkerOptions.workerSrc = worker + '?v=2'

export async function read(file) {
  const task=getDocument({data:await file.arrayBuffer(),isEvalSupported:false})
  try {
    const doc=await task.promise
    let text=''
    for(let n=1;n<=doc.numPages;n++){
      const page=await doc.getPage(n)
      text+=' '+(await page.getTextContent()).items.map(item=>item.str).join(' ')
    }
    return {baslik:file.name.replace(/\.pdf$/i,'').slice(0,200),sorular:parse(text)}
  } finally {await task.destroy()}
}
