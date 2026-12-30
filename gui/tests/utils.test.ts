import assert from 'node:assert/strict'
import { test } from 'node:test'
import { getAge } from '../src/utils/getAge.ts'
import { serverUrl } from '../src/utils/serverUrl.ts'
import { encodeWav, toInt16 } from '../src/utils/wav.ts'

test('age counts the birthday and uses Ukrainian plurals', () => {
  const today = new Date(2026, 5, 15)
  assert.equal(getAge('2000-06-15', today), '26 років')
  assert.equal(getAge('2000-06-16', today), '25 років')
  assert.equal(getAge('2015-01-01', today), '11 років')
  assert.equal(getAge('2005-01-01', today), '21 рік')
  assert.equal(getAge('2004-01-01', today), '22 роки')
})

test('wav has a valid header and all samples', async () => {
  const blob = encodeWav([toInt16(new Float32Array([0, 1])), toInt16(new Float32Array([-2]))])
  const view = new DataView(await blob.arrayBuffer())
  assert.equal(view.byteLength, 50)
  assert.equal(view.getUint32(4, true), 42)
  assert.equal(view.getUint32(24, true), 16000)
  assert.equal(view.getUint32(40, true), 6)
  assert.deepEqual([44, 46, 48].map(i => view.getInt16(i, true)), [0, 32767, -32767])
})

test('clinic address becomes an encrypted origin', () => {
  assert.equal(serverUrl(' clinic.med-voice.com '), 'https://clinic.med-voice.com')
  assert.equal(serverUrl('https://clinic.med-voice.com/auth/login'), 'https://clinic.med-voice.com')
  assert.equal(serverUrl('http://clinic.med-voice.com'), 'https://clinic.med-voice.com')
  assert.equal(serverUrl('http://clinic.localhost:8000'), 'http://clinic.localhost:8000')
  assert.equal(serverUrl(''), undefined)
  assert.equal(serverUrl('not an address'), undefined)
})
