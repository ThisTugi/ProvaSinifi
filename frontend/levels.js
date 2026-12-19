export const levels={guclu:'İleri',orta:'Orta',zayif:'Temel'}

// Python round uses the even neighbour on ties (e.g. 4.5 -> 4).
function quota(n){
  return Math.max(2,n%2===0.5?Math.floor(n):Math.round(n))
}

export function firstRound(count,exam,events){
  const start=events.find(e=>e.tip==='basladi')
  const roster=start?.ogrenciler.filter(p=>p.rol==='sinif')
  const questions=start?.sorular||exam.sorular
  const replies=new Map()
  for(const e of [...events].reverse()){
    if(e.tip==='istatistik'||e.tip==='duzeltildi')break
    if(e.tip==='ogrenci_cevapladi')replies.set(e.ogrenci+'/'+e.soru,e)
  }
  return Array.from({length:roster?.length??count},(_,i)=>{
    const ad=roster?.[i].ad??'Ogrenci-'+(i+1)
    const level=roster?.[i].seviye??(i<quota(count*.2)?'guclu':i>=count-quota(count*.3)?'zayif':'orta')
    const answers=questions.map(q=>replies.get(ad+'/'+q.id))
    const correct=answers.filter((a,j)=>a&&a.cevap===questions[j].anahtar).length
    const score=answers.every(Boolean)?100*correct/questions.length:null
    return {i,ad,level,score,answers,correct}
  })
}

export function defaults(count){
  const guclu=quota(count*.2), zayif=quota(count*.3)
  return {guclu,orta:count-guclu-zayif,zayif}
}

export function adjust(values,key,delta){
  const others=Object.keys(levels).filter(k=>k!==key)
  // Take from the largest group, return to the smallest.
  const other=others.sort((a,b)=>delta*(values[b]-values[a]))[0]
  if(values[key]+delta<0||values[other]-delta<0)return values
  return {...values,[key]:values[key]+delta,[other]:values[other]-delta}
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
