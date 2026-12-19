import test from 'node:test'
import assert from 'node:assert/strict'
import {review} from './review.js'
import {firstRound} from './levels.js'

test('Son durum sağlam olsa da ilk gerekçe ve iki düzeltme korunur',()=>{
  const question={id:5,anahtar:'A'}
  const intermediate={id:5,anahtar:'C'}
  const final={...intermediate,metin:'Yeni metin'}
  const events=[
    {tip:'soru_durumu',soru:5,durum:'supheli',sebepler:['yanlis_anahtar']},
    {tip:'duzeltildi',soru:5,eski:question,yeni:intermediate},
    {tip:'soru_durumu',soru:5,durum:'supheli',sebepler:['belirsiz']},
    {tip:'duzeltildi',soru:5,eski:intermediate,yeni:final},
    {tip:'soru_durumu',soru:5,durum:'saglam'}
  ].reverse()
  const item=review(question,events)
  assert.equal(item.status,'saglam')
  assert.equal(item.flagged,true)
  assert.equal(item.final,final)
  assert.deepEqual(item.fixes.map(f=>f.yeni),[intermediate,final])
  assert.equal(item.reasons.length,2)
  assert.equal(review({id:4},events).flagged,false)
})

test('Zaman aşımı eksik yanıtlı öğrenciye aittir, benzer kimliğe taşınmaz',()=>{
  const ogrenciler=['Ogrenci-1','Ogrenci-10'].map(ad=>({ad,rol:'sinif',isim:'Elif',kisilik_ad:'Titiz'}))
  const events=[{tip:'hata',son:false,mesaj:'Ogrenci-10 cevap veremedi'},{tip:'basladi',ogrenciler}]
  const [one,ten]=firstRound(2,{sorular:[{id:1}]},events)
  assert.equal(one.timeout,false)
  assert.equal(ten.timeout,true)
  assert.equal(ten.score,null)
  assert.equal(ten.name,'Elif')
  assert.equal(ten.personality,'Titiz')
})
