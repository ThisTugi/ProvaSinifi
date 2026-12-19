export const levels={guclu:'İleri',orta:'Orta',zayif:'Temel'}

// Python round uses the even neighbour on ties (e.g. 4.5 -> 4).
function quota(n){
  return Math.max(2,n%2===0.5?Math.floor(n):Math.round(n))
}

export function warningStudent(e){
  return e.ogrenci??e.mesaj?.match(/^Ogrenci-\d+/)?.[0]
}

export function firstRound(count,exam,events){
  const start=events.find(e=>e.tip==='basladi')
  const roster=start?.ogrenciler.filter(p=>p.rol==='sinif')
  const questions=start?.sorular||exam.sorular
  const replies=new Map()
  for(const e of [...events].reverse()){
    if(e.tip==='istatistik'||e.tip==='duzeltildi')break
    const key=e.ogrenci+'/'+e.soru
    if(e.tip==='ogrenci_cevapladi'&&!replies.has(key))replies.set(key,e)
  }
  return Array.from({length:roster?.length??count},(_,i)=>{
    const ad=roster?.[i].ad??'Ogrenci-'+(i+1)
    const level=roster?.[i].seviye??(i<quota(count*.2)?'guclu':i>=count-quota(count*.3)?'zayif':'orta')
    const answers=questions.map(q=>replies.get(ad+'/'+q.id))
    const correct=answers.filter((a,j)=>a&&a.cevap===questions[j].anahtar).length
    const score=answers.every(Boolean)?100*correct/questions.length:null
    const name=roster?.[i].isim||ad.replace('Ogrenci-','Öğrenci ')
    const personality=roster?.[i].kisilik_ad
    const timeout=events.some(e=>e.tip==='hata'&&e.son===false&&warningStudent(e)===ad)
    return {i,ad,name,personality,timeout,level,score,answers,correct}
  })
}

export function defaults(count){
  const guclu=quota(count*.2), zayif=quota(count*.3)
  return {guclu,orta:count-guclu-zayif,zayif}
}

export function total(values){
  return Object.values(values).reduce((sum,n)=>sum+n,0)
}

export function adjust(values,key,delta){
  const count=total(values)+delta
  if(count<4||count>20||values[key]+delta<0)return values
  return {...values,[key]:values[key]+delta}
}
export function estimate(students,values){
  let weighted=0,total=0
  const missing=[]
  for(const [key,label] of Object.entries(levels)){
    if(!values[key])continue
    const group=students.filter(s=>s.level===key&&Number.isFinite(s.score))
    if(!group.length){missing.push(label);continue}
    weighted+=values[key]*group.reduce((sum,s)=>sum+s.score,0)/group.length
    total+=values[key]
  }
  return {missing,average:missing.length||!total?null:weighted/total}
}
