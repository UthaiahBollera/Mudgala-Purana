// Same-origin media only. This stores audio blobs, not identities or analytics.
window.mudgalaAudioCache = (() => {
  const lifetime = 14 * 24 * 60 * 60 * 1000;
  const budget = 12 * 1024 * 1024;
  const maxEntries = 180;
  const maxClip = 512 * 1024;
  const shaPattern = /^[a-f0-9]{64}$/;
  const pending = new Map();
  let opening;
  function db() {
    if (opening) return opening;
    opening = new Promise(resolve => {
      let request;
      try { request = indexedDB.open('mudgala-verse-audio', 1); }
      catch { resolve(null); return; }
      request.onupgradeneeded = () => {
        request.result.createObjectStore('audio', {keyPath:'sha'});
        request.result.createObjectStore('index', {keyPath:'sha'});
      };
      request.onsuccess = () => {
        const database = request.result;
        database.onversionchange = () => { database.close(); opening = undefined; };
        resolve(database);
      };
      request.onerror = request.onblocked = () => resolve(null);
    });
    return opening;
  }
  function safe(clip) {
    if (!clip || !shaPattern.test(clip.sha256)) return null;
    try {
      const u = new URL(clip.url, location.origin);
      return u.origin===location.origin && !u.search && !u.hash &&
        u.pathname.endsWith('.'+clip.sha256.slice(0,12)+'.mp3') &&
        /^\/redesign-assets\/audio\/[1-9]-\d+-\d+\.[a-f0-9]{12}\.mp3$/.test(u.pathname) ? u.href : null;
    } catch { return null; }
  }
  async function read(clips) {
    try {
      const database = await db();
      if (!database) return new Map();
      return await new Promise(resolve => {
        const result = new Map();
        const t = database.transaction('audio','readonly');
        const store = t.objectStore('audio');
        for (const clip of clips) if (safe(clip)) {
          const req = store.get(clip.sha256);
          req.onsuccess = () => {
            const row = req.result;
            if (row?.expires>Date.now() && row.blob instanceof Blob &&
                row.blob.size>0 && row.blob.size<=maxClip && row.blob.type==='audio/mpeg')
              result.set(clip.sha256,row.blob);
          };
        }
        t.oncomplete = () => resolve(result);
        t.onerror = t.onabort = () => resolve(new Map());
      });
    } catch { return new Map(); }
  }
  async function save(sha, blob) {
    const database = await db();
    if (!database) return;
    return new Promise(resolve => {
      const t = database.transaction(['audio','index'],'readwrite');
      const audio = t.objectStore('audio');
      const index = t.objectStore('index');
      const now = Date.now();
      const q = index.getAll();
      q.onsuccess = () => {
        let bytes = blob.size, count = 1;
        for (const row of q.result.sort((a,b)=>b.expires-a.expires)) {
          if (row.sha===sha) continue;
          if (row.expires<=now || count>=maxEntries || bytes+row.size>budget) {
            audio.delete(row.sha);
            index.delete(row.sha);
          } else { bytes+=row.size; count++; }
        }
        const expires=now+lifetime;
        audio.put({sha,blob,expires});
        index.put({sha,size:blob.size,expires});
      };
      t.oncomplete = t.onerror = t.onabort = () => resolve();
    });
  }
  function remember(clip) {
    const url = safe(clip);
    if (!url) return Promise.resolve(null);
    if (pending.has(clip.sha256)) return pending.get(clip.sha256);
    const loading = (async () => {
      try {
        if (!(await db())) return null;
        const hit = (await read([clip])).get(clip.sha256);
        if (hit) return hit;
        const response = await fetch(url,{cache:'force-cache',credentials:'same-origin',redirect:'error',
          referrerPolicy:'no-referrer'});
        if (!response.ok || response.status!==200 || response.headers.get('Content-Type')?.split(';')[0]!=='audio/mpeg' ||
            Number(response.headers.get('Content-Length'))>maxClip) return null;
        const reader=response.body?.getReader();
        if (!reader) return null;
        let size=0;
        const chunks=[];
        for (;;) {
          const {done,value}=await reader.read();
          if(done) break;
          size+=value.byteLength;
          if(size>maxClip){await reader.cancel();return null;}
          chunks.push(value);
        }
        if(!size) return null;
        const blob=new Blob(chunks,{type:'audio/mpeg'});
        const digest = new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer()));
        const hex = Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('');
        if (hex!==clip.sha256) return null;
        await save(clip.sha256,blob);
        return blob;
      } catch { return null; }
    })();
    pending.set(clip.sha256,loading);
    void loading.finally(()=>pending.delete(clip.sha256));
    return loading;
  }
  return {read,remember};
})();
