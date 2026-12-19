async function request(path, body) {
  const response = await fetch('/api/' + path, body && {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body)
  })
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    throw Error(typeof data?.detail === 'string' ? data.detail : 'Sunucu yanıt vermedi. Bağlantıyı kontrol edin.')
  }
  return data
}

export const api = {
  replay: () => request('kayitlar/zor2/oynat?hiz=4', {}),
  example: () => request('ornek-sinav'),
  exam: id => request('sinav/' + encodeURIComponent(id)),
  async start(exam, sinif_mevcudu) {
    const {sinav_id} = await request('sinav', exam)
    const {calisma_id} = await request('sinav/' + encodeURIComponent(sinav_id) + '/calistir', {sinif_mevcudu})
    return calisma_id
  },
  stream(id, receive) {
    const source = new EventSource('/api/calisma/' + encodeURIComponent(id) + '/akis')
    source.onmessage = ({data}) => {
      try { receive(JSON.parse(data)) }
      catch { receive({tip:'hata', mesaj:'Akış verisi okunamadı.'}) }
    }
    source.onerror = () => { if (source.readyState === EventSource.CLOSED) receive({tip:'hata', son:true, mesaj:'Sınıf bağlantısı kesildi.'}) }
    return () => source.close()
  },
  async report(id) {
    for(let i=0;i<5;i++){
      const data=await request('calisma/' + encodeURIComponent(id) + '/rapor')
      if(data.durum==='hata')throw Error(data.mesaj)
      if(data.durum!=='calisiyor')return data
      await new Promise(resolve=>setTimeout(resolve,500))
    }
    throw Error('Rapor henüz hazır değil.')
  }
}


