import test from 'node:test'
import assert from 'node:assert/strict'
import {imageBoxes,markers,assign} from './figures.js'

const OPS={save:1,restore:2,transform:3,paintImageXObject:4}

test('Resim kutusu iç içe dönüşümlerden hesaplanır, restore sonrası eskiye döner',()=>{
  const list={
    fnArray:[OPS.save,OPS.transform,OPS.save,OPS.transform,OPS.paintImageXObject,OPS.restore,OPS.restore,OPS.save,OPS.transform,OPS.paintImageXObject,OPS.restore],
    argsArray:[null,[1,0,0,1,50,100],null,[200,0,0,120,0,0],['a'],null,null,null,[100,0,0,-80,300,400],['b'],null]
  }
  assert.deepEqual(imageBoxes(list,OPS),[[50,100,250,220],[300,320,400,400]])
})

test('Soru numaraları ilk geçtikleri yerden alınır, anahtardaki tekrar sayılmaz',()=>{
  const item=(str,y)=>({str,transform:[1,0,0,1,60,y]})
  const found=markers([item('1. Grafiğe göre',700),item('A) 12. ay',680),item('Soru 2) Üçgende',400),item('1. C',100)],[1,2],1)
  assert.deepEqual(found,[{id:1,page:1,y:700},{id:2,page:1,y:400}])
})

test('Resim hemen üstündeki soruya, sayfa başındaki resim önceki sayfanın son sorusuna gider',()=>{
  const marks=[{id:1,page:1,y:700},{id:2,page:1,y:400},{id:3,page:2,y:500}]
  const result=assign([
    {page:1,box:[60,760,200,800]},   // ilk sorudan önce: logo, atılır
    {page:1,box:[60,480,300,680]},   // 1. sorunun altında
    {page:1,box:[320,480,500,680]},  // 1. sorunun ikinci resmi: birleşir
    {page:1,box:[60,300,70,310]},    // küçük süs, atılır
    {page:2,box:[60,600,300,800]},   // sayfa başı: 2. soruya
    {page:2,box:[60,200,300,450]}    // 3. sorunun altında
  ],marks)
  assert.deepEqual([...result.keys()].sort(),[1,2,3])
  assert.deepEqual(result.get(1),{page:1,box:[60,480,500,680]})
  assert.equal(result.get(2).page,2)
  assert.deepEqual(result.get(3).box,[60,200,300,450])
})
