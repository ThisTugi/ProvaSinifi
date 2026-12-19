import test from 'node:test'
import assert from 'node:assert/strict'
import {tidy} from './names.js'

test('tarama satırından avcı listesi çıkar',()=>{
  assert.equal(tidy('Tarama başlıyor: 6 soru, avcılar Zeki, Karsit, Mal, 8 öğrencilik sınıf.'),'Tarama başlıyor: 6 soru, 8 öğrencilik sınıf.')
})
test('ajan adları açıklayıcı adlara çevrilir',()=>{
  assert.equal(tidy("Mal'ın bulgusu şans; Karsit'in itirazı güçlü. Mal ipucu dedi."),"Tembel'in bulgusu şans; Karşıt'ın itirazı güçlü. Tembel ipucu dedi.")
  assert.equal(tidy('(Zeki, Karsit + sınıf)'),'(Zeki, Karşıt + sınıf)')
})
test('avcı sözcüğü ekleriyle değişir, başka sözcüklere dokunulmaz',()=>{
  assert.equal(tidy('Tüm avcılar aynı fikirde; avcıların onayı alındı.'),'Tüm denetçiler aynı fikirde; denetçilerin onayı alındı.')
  assert.equal(tidy('Malzeme ve normal metin'),'Malzeme ve normal metin')
})
