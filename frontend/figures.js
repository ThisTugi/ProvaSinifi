// PDF sayfasındaki resimleri bulur ve hemen üstünde başlayan soruya bağlar.
// Saf hesap: pdf.js ve tarayıcı olmadan test edilebilir (figures.test.js).

const mul=(m,n)=>[
  m[0]*n[0]+m[2]*n[1], m[1]*n[0]+m[3]*n[1],
  m[0]*n[2]+m[2]*n[3], m[1]*n[2]+m[3]*n[3],
  m[0]*n[4]+m[2]*n[5]+m[4], m[1]*n[4]+m[3]*n[5]+m[5]
]

// Operatör listesinde çizilen resimlerin sayfa koordinatlarındaki kutuları: [x0,y0,x1,y1].
// Resim birim kareye çizilir; o anki dönüşüm matrisi kareyi sayfadaki yerine taşır.
export function imageBoxes({fnArray,argsArray},OPS){
  const paints=new Set([OPS.paintImageXObject,OPS.paintInlineImageXObject,OPS.paintImageXObjectRepeat].filter(Boolean))
  const stack=[]
  const boxes=[]
  let ctm=[1,0,0,1,0,0]
  fnArray.forEach((fn,i)=>{
    if(fn===OPS.save)stack.push(ctm)
    else if(fn===OPS.restore)ctm=stack.pop()??ctm
    else if(fn===OPS.transform)ctm=mul(ctm,argsArray[i])
    else if(paints.has(fn)){
      const xs=[ctm[4],ctm[0]+ctm[4],ctm[2]+ctm[4],ctm[0]+ctm[2]+ctm[4]]
      const ys=[ctm[5],ctm[1]+ctm[5],ctm[3]+ctm[5],ctm[1]+ctm[3]+ctm[5]]
      boxes.push([Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)])
    }
  })
  return boxes
}

// Metin öğelerinden soru numaralarının yerini çıkarır. Yalnız okunan sınavdaki
// numaralar ve her numaranın ilk geçtiği yer alınır (cevap anahtarındaki "1. C" sayılmaz).
export function markers(items,ids,page){
  const wanted=new Set(ids)
  const found=[]
  for(const item of items){
    const id=Number(/^\s*(?:Soru\s*)?(\d{1,2})[.)](?:\s|$)/i.exec(item.str)?.[1])
    if(wanted.delete(id))found.push({id,page,y:item.transform[5]})
  }
  return found
}

// boxes: [{page,box}], marks: [{id,page,y}] (PDF'te y yukarı doğru artar).
// Her resim, aynı sayfada resmin ortasından yukarıda başlayan en yakın soruya gider;
// sayfanın başındaki resim bir önceki sayfanın son sorusuna aittir. Sahipsiz resim
// (ilk sorudan önceki logo, başlık) ve 30 punto altı süsler atılır.
// Dönen: Map(soru id -> {page, box}) ; bir sorunun birden çok resmi tek kutuda birleşir.
export function assign(boxes,marks){
  const result=new Map()
  for(const {page,box} of boxes){
    if(box[2]-box[0]<30||box[3]-box[1]<30)continue
    const middle=(box[1]+box[3])/2
    const above=marks.filter(m=>m.page===page&&m.y>=middle).sort((a,b)=>a.y-b.y)[0]
    const earlier=marks.filter(m=>m.page<page).sort((a,b)=>b.page-a.page||a.y-b.y)[0]
    const owner=above??earlier
    if(!owner)continue
    const old=result.get(owner.id)
    if(old&&old.page!==page)continue
    result.set(owner.id,{page,box:old?[
      Math.min(old.box[0],box[0]),Math.min(old.box[1],box[1]),
      Math.max(old.box[2],box[2]),Math.max(old.box[3],box[3])
    ]:box})
  }
  return result
}
