// Metni PDF'te okunamayan (formül/görsel) soru ya da şık için yer tutucu; yine de anahtar seçilebilir.
export const BOS_SORU='Soru metni PDF\'ten okunamadı (formül ya da görsel olabilir).'
export const BOS_SIK='(şık metni okunamadı)'

export function parse(text) {
  const [body,key='']=text.split(/cevap\s+anahtar[ıi]/i)
  const numbered=[...key.matchAll(/(\d{1,2})\s*[-.):=]?\s*([A-F])\b/gi)]
  const answers=new Map(numbered.map(([,n,c])=>[Number(n),c.toUpperCase()]))
  const letters=!numbered.length&&/^[\s:;,A-F-]+$/i.test(key)?key.toUpperCase().match(/[A-F]/g):null
  const blocks=body.split(/(?:^|\s)(?:Soru\s*)?(\d{1,2})[.)]\s+/i)
  const sorular=[]
  for(let i=1;i<blocks.length;i+=2){
    const id=Number(blocks[i])
    // Şık harfi satır başında ya da boşluktan sonra gelir; boşluğu tüketmeyiz ki metni PDF'te
    // görsel/formül olan "A) B) C) D) E)" gibi yan yana harfler de ayrı şık olarak okunsun.
    const [question,...parts]=blocks[i+1].split(/(?:^|(?<=\s))([A-F])[.)]/)
    const metin=question.trim()||BOS_SORU
    const siklar={}
    for(let j=0;j<parts.length;j+=2){
      const value=parts[j+1].trim()||BOS_SIK
      if(value.length>500||parts[j] in siklar)throw Error(id+'. sorunun şıkları okunamadı.')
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
