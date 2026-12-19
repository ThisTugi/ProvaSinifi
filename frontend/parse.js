export function parse(text) {
  const [body,key='']=text.split(/cevap\s+anahtar[ıi]/i)
  const numbered=[...key.matchAll(/(\d{1,2})\s*[-.):=]?\s*([A-F])\b/gi)]
  const answers=new Map(numbered.map(([,n,c])=>[Number(n),c.toUpperCase()]))
  const letters=!numbered.length&&/^[\s:;,A-F-]+$/i.test(key)?key.toUpperCase().match(/[A-F]/g):null
  const blocks=body.split(/(?:^|\s)(?:Soru\s*)?(\d{1,2})[.)]\s+/i)
  const sorular=[]
  for(let i=1;i<blocks.length;i+=2){
    const id=Number(blocks[i])
    const [question,...parts]=blocks[i+1].split(/\s+([A-F])[.)]\s*/)
    const metin=question.trim()
    const siklar={}
    for(let j=0;j<parts.length;j+=2){
      const value=parts[j+1].trim()
      if(!value||value.length>500||parts[j] in siklar)throw Error(id+'. sorunun şıkları okunamadı.')
      siklar[parts[j]]=value
    }
    if(!metin||metin.length>2000||parts.length<4||sorular.some(q=>q.id===id))
      throw Error(id+'. soru okunamadı. Soru numaralarını ve şıkları kontrol edin.')
    const answer=answers.get(id)??(letters?.length===((blocks.length-1)/2)?letters[sorular.length]:null)
    sorular.push({id,metin,siklar,anahtar:answer in siklar?answer:''})
  }
  if(!sorular.length||sorular.length>30)throw Error('1–30 numaralı soru ve A) B) biçiminde seçenekler içeren metin tabanlı PDF seçin.')
  return sorular
}
