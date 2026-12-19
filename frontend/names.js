// Sunucudan gelen Başöğretmen metinlerindeki iç ajan adlarını öğretmenin anlayacağı adlara çevirir.
const letter="\\p{L}"
const front=s=>s.replace(/[aıu]/g,c=>({a:'e',ı:'i',u:'ü'})[c])
const back=s=>s.replace(/[ei]/g,c=>({e:'a',i:'ı'})[c])
const agents='(?:Zeki|Karsit|Mal)'

export function tidy(text){
  if(typeof text!=='string')return text
  return text
    .replace(new RegExp(`,?\\s*avcılar ${agents}(?:, ${agents})*`),'')
    .replace(new RegExp(`(?<!${letter})Mal(?:(['’])(${letter}+))?(?!${letter})`,'gu'),(_,q,s)=>'Tembel'+(s?q+front(s):''))
    .replace(new RegExp(`(?<!${letter})Karsit(?:(['’])(${letter}+))?`,'gu'),(_,q,s)=>'Karşıt'+(s?q+back(s):''))
    .replace(new RegExp(`(?<!${letter})([Aa])vcı(${letter}*)`,'gu'),(_,a,s)=>(a==='A'?'Denetçi':'denetçi')+front(s))
}
