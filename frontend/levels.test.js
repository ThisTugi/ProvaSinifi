import assert from 'node:assert/strict'
import test from 'node:test'
import {firstRound} from './levels.js'

test('Önizlemede 10 ve 15 kişilik sınıflar sunucuyla aynı dağılımı kullanır',()=>{
  for (const [count,expected] of [[10,[2,5,3]],[15,[3,8,4]],[4,[2,0,2]]]){
    const roster=firstRound(count,{sorular:[{id:1}]},[])
    assert.deepEqual(['guclu','orta','zayif'].map(l=>roster.filter(s=>s.level===l).length),expected)
  }
})

test('İlk tur sunucudaki seviyeyi kullanır, eksik öğrenciyi ve tekrar testi dışlar',()=>{
  const sorular=[{id:1,anahtar:'A'},{id:2,anahtar:'B'}]
  const answer=(ogrenci,soru,cevap)=>({tip:'ogrenci_cevapladi',ogrenci,soru,cevap})
  const events=[
    {tip:'basladi',sorular,ogrenciler:[{ad:'X',rol:'sinif',seviye:'orta'},{ad:'Y',rol:'sinif',seviye:'guclu'}]},
    answer('X',1,'A'),answer('X',2,null),answer('Y',1,'A'),
    {tip:'istatistik',tur:1},answer('X',2,'B')
  ]
  const [x,y]=firstRound(4,{sorular},events.reverse())
  assert.equal(x.level,'orta')
  assert.equal(x.score,50)
  assert.equal(y.score,null)
})

import {defaults,adjust,estimate} from './levels.js'

test('Dağılım her değişiklikte toplamı korur',()=>{
  for(let n=4;n<=20;n++){
    let mix=defaults(n)
    for(const key of Object.keys(mix)){
      for(let j=0;j<=n;j++)mix=adjust(mix,key,1)
      assert.equal(mix[key],n)
      for(let j=0;j<=n;j++)mix=adjust(mix,key,-1)
      assert.equal(mix[key],0)
      assert.equal(Object.values(mix).reduce((a,b)=>a+b),n)
    }
  }
})

test('Ağırlıklı tahmin eksik grupları sıfır saymaz',()=>{
  const students=[{level:'guclu',score:80},{level:'guclu',score:100},{level:'zayif',score:40}]
  assert.equal(estimate(students,{guclu:3,orta:0,zayif:1}).average,77.5)
  assert.equal(estimate(students,defaults(10)).average,null)
})
