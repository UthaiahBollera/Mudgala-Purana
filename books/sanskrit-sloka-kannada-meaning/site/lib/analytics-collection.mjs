// Only this public site and this GA4 stream. Do not forward request headers or raw URLs.
export const origin = 'https://mudgalapurana.com';
const chapters = [54, 74, 51, 52, 45, 45, 16, 50, 41];
const book = '/kn/mudgala-purana/';
const publicPages = new Set(['/', '/downloads/', '/buy/', '/about-the-purana/', '/our-mission/',
  '/kn/about-the-purana/', '/kn/our-mission/', book, book+'chapters/', book+'prarambha/']);
const publicFiles = new Map([
  ['pdf','/book/mudgala-purana-nine-khandas-kannada.pdf'],
  ['epub','/book/mudgala-purana.epub'],
]);
export function isPublicPage(path) {
  if (typeof path !== 'string' || path.length > 80) return false;
  if (publicPages.has(path)) return true;
  const match = /^\/kn\/mudgala-purana\/khanda-([1-9])\/(?:(\d{1,2})\/)?$/.exec(path);
  return !!match && (!match[2] || /^[1-9]\d?$/.test(match[2]) && Number(match[2]) <= chapters[Number(match[1])-1]);
}

const sources = new Set(['search','social','referral','internal','no_referrer']);

export function buildPayload(data, country) {
  if (!data || Array.isArray(data) || typeof data !== 'object' ||
      !isPublicPage(data.path) || !sources.has(data.source) || typeof data.client !== 'string' ||
      !/^[1-9]\d{8,9}\.[1-9]\d{8,9}$/.test(data.client)) return null;
  const keys = Object.keys(data).sort().join(',');
  let params = {page_location: origin + data.path, mp_arrival_source: data.source};
  if (data.event === 'file_download') {
    if (keys !== 'client,event,format,path,source' || !publicFiles.has(data.format)) return null;
    const path = publicFiles.get(data.format);
    params = {...params, file_name: path.split('/').at(-1), file_extension: data.format, link_url: origin + path};
  } else if (data.event !== 'page_view' || keys !== 'client,event,path,source') return null;
  return {client_id:data.client, consent:{ad_user_data:'DENIED',ad_personalization:'DENIED'},
    events:[{name:data.event,params}],
    ...(typeof country === 'string' && /^[A-Z]{2}$/.test(country) && !['XX','ZZ','EU','AP'].includes(country)
      ? {user_location:{country_id:country}} : {})};
}

const respond = (status) => new Response(null,{status,headers:{'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}});
async function readJson(request) {
  const reader=request.body?.getReader();
  if (!reader) return null;
  let bytes=0;
  const chunks=[];
  for (;;) {
    const {done,value}=await reader.read();
    if (done) break;
    bytes+=value.byteLength;
    if (bytes>512) {await reader.cancel(); return null;}
    chunks.push(value);
  }
  return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(Buffer.concat(chunks)));
}

export async function collect(request,env=process.env,post=fetch) {
  const url=new URL(request.url);
  if (env.VERCEL_ENV !== 'production' || url.origin !== origin || url.search ||
      !['/api/reader-analytics','/api/reader-analytics/'].includes(url.pathname)) return respond(404);
  if (request.method !== 'POST') return respond(405);
  const headers=request.headers;
  if (headers.get('origin')!==origin || headers.get('sec-fetch-site')!=='same-origin' ||
      !/(^|;\s*)__Host-mp-analytics-v2=1(;|$)/.test(headers.get('cookie')||'') ||
      headers.get('content-type')?.split(';')[0] !== 'application/json') return respond(403);
  const secret=env.MUDGALA_GA4_API_SECRET;
  if (typeof secret!=='string' || !/^[A-Za-z0-9_-]{10,128}$/.test(secret)) return respond(503);
  let payload;
  try { payload=buildPayload(await readJson(request), headers.get('x-vercel-ip-country')); }
  catch { return respond(400); }
  if (!payload) return respond(400);
  const endpoint=new URL('https://www.google-analytics.com/mp/collect');
  endpoint.searchParams.set('measurement_id','G-FDTSHSY188');
  endpoint.searchParams.set('api_secret',secret);
  try {
    const response=await post(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload),redirect:'error',signal:AbortSignal.timeout(2500)});
    return respond(response.ok?204:502);
  } catch {return respond(502);}
}
