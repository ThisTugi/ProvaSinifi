import test from 'node:test'
import assert from 'node:assert/strict'
import {parse, BOS_SORU, BOS_SIK} from './parse.js'

test('normal soru ve anahtar okunur', () => {
  const [s] = parse('1. Bir sayının yarısı kaçtır? A) 1 B) 2 C) 3 D) 4 Cevap Anahtarı 1-B')
  assert.equal(s.metin, 'Bir sayının yarısı kaçtır?')
  assert.deepEqual(s.siklar, {A: '1', B: '2', C: '3', D: '4'})
  assert.equal(s.anahtar, 'B')
})

test('metni formül/görsel olan soruda A–E yine ayrı şık olur, anahtar seçilebilir', () => {
  const [s] = parse('21. A) B) C) D) E)')
  assert.equal(s.metin, BOS_SORU)
  assert.deepEqual(Object.keys(s.siklar), ['A', 'B', 'C', 'D', 'E'])
  assert.ok(Object.values(s.siklar).every(v => v === BOS_SIK))
  assert.equal(s.anahtar, '')
})

test('şık metninde boşluksuz harf parantezi bölünmez', () => {
  const [s] = parse('1. f(x) = 2x ise f(A) kaçtır? A) 2A B) A+1 C) 0 D) 1')
  assert.equal(s.metin, 'f(x) = 2x ise f(A) kaçtır?')
  assert.deepEqual(s.siklar, {A: '2A', B: 'A+1', C: '0', D: '1'})
})
