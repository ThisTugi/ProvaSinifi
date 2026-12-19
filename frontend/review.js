const reasons={
  yanlis_anahtar:'Yanlış cevap anahtarı', iki_cevapli:'İki doğru seçenek',
  belirsiz:'Belirsiz ifade', ipucu_veriyor:'Cevaba yönlendiren ipucu',
  negatif_ayirt_edicilik:'Negatif ayırt edicilik', olu_celdirici:'İşlevsiz çeldirici'
}

export function review(question,events,report){
  const result=report?.sorular?.find(q=>q.id===question.id)
  // Events arrive newest first. Keep the whole revision history, including repeated fixes.
  const history=events.filter(e=>e.soru===question.id)
  const states=history.filter(e=>e.tip==='soru_durumu')
  const fixes=history.filter(e=>e.tip==='duzeltildi').reverse()
  if(!fixes.length&&result?.duzeltme)fixes.push(result.duzeltme)
  const flags=states.filter(e=>e.durum==='supheli')
  const codes=new Set(flags.flatMap(e=>e.sebepler??[]))
  return {
    question, fixes,
    status:result?.durum??states[0]?.durum??'bekliyor',
    flagged:flags.length>0,
    reasons:[...codes].map(code=>reasons[code]??code),
    final:result?.duzeltme?.yeni??fixes.at(-1)?.yeni??question,
    retest:result?.duzeltme?.tekrar_test
  }
}
