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
const languageCodes = new Set(['kn','mr','gu','sa','en','hi','fr','ta','te','ru','zh','ar','ml','as','or','es','de','pt','ja']);
const readerRoute = /^\/([a-z]{2,3})\/mudgala-purana\/(?:(?:khanda-([1-9])\/(?:(?:([1-9]\d?)\/))?))?$/;
function publicReader(path) {
  const route = readerRoute.exec(path);
  return route && languageCodes.has(route[1]) &&
    (!route[3] || Number(route[3]) <= chapters[Number(route[2])-1]) ? route : null;
}
const viewportBands = new Set(['compact','medium','wide']);
const loadBands = new Set(['under_1s','1_to_3s','3_to_10s','over_10s']);
const errorKinds = new Set(['js_error','promise_rejection','resource_error']);
export function isPublicPage(path) {
  if (typeof path !== 'string' || path.length > 80) return false;
  if (publicPages.has(path)) return true;
  return Boolean(publicReader(path));
}

const sources = new Set(['search','social','referral','internal','no_referrer']);

const actions = {
  chapter_open: new Set(['open']),
  chapter_progress: new Set(['p25','p50','p75','end']),
  reader_navigation: new Set(['next','previous','khanda_picker','chapter_picker','chapter_list','read_online','verse_jump','continue_reading']),
  reader_control: new Set(['grouped','individual','font_smaller','font_larger','focus_mode','meaning_toggle']),
  audio_playback: new Set(['requested','started','paused','finished','error']),
  language_use: new Set(['list_open','edition_open','list_matches','list_empty']),
  search_use: new Set(['submit','results','empty','result_open']),
};
const chapterOnly = new Set(['chapter_open','chapter_progress','reader_control','audio_playback']);
const choices = new Set(['new','returning']);
const deviceTypes = new Set(['touch','pointer']);
const permittedKeys = new Set(['event','path','source','client','session','device','browser','action','format','scope','duration','language','viewport','metric']);
export function buildPayload(data, country) {
  if (!data || Array.isArray(data) || typeof data !== 'object' ||
      !isPublicPage(data.path) || !sources.has(data.source) || typeof data.client !== 'string' ||
      !/^[1-9]\d{8,9}\.[1-9]\d{8,9}$/.test(data.client) || Object.keys(data).some(k=>!permittedKeys.has(k))) return null;
  if (!Number.isInteger(data.session) || data.session < 1000000000 || data.session > 9999999999 || !deviceTypes.has(data.device)) return null;
  const route = publicReader(data.path);
  const onChapter = Boolean(route?.[3]);
  let params = {page_location:origin+data.path,mp_arrival_source:data.source,session_id:data.session,mp_device:data.device};
  if (route) params.mp_edition=route[1];
  else if (data.path.startsWith(book)) params.mp_edition='kn';
  if (route?.[2]) params.mp_khanda=Number(route[2]);
  const extras = Object.keys(data).filter(key=>!['client','event','path','source','session','device'].includes(key)).sort().join(',');
  if (data.event === 'page_view') {
    if (extras!=='browser,viewport' || !choices.has(data.browser) || !viewportBands.has(data.viewport)) return null;
    params.mp_viewport=data.viewport;
    params.mp_browser_type=data.browser;
  } else if (data.event === 'file_download' || data.event === 'pdf_view') {
    if (extras!=='action,format,scope' || !publicFiles.has(data.format) ||
        (data.event==='pdf_view' ? data.format!=='pdf' || data.action!=='view' : data.action!=='download') ||
        (data.scope!=='full' && (typeof data.scope!=='string'||!/^[1-9]$/.test(data.scope)))) return null;
    const path=data.scope==='full'?publicFiles.get(data.format):`/book/mudgala-purana-khanda-${data.scope}-illustrated.${data.format}`;
    params={...params,mp_action:data.action,mp_file_scope:data.scope,mp_edition:'kn',file_name:path.split('/').at(-1),file_extension:data.format,link_url:origin+path};
  } else if (data.event==='reading_active') {
    if (extras!=='duration' || !onChapter || !Number.isInteger(data.duration) || data.duration<1000 || data.duration>15000) return null;
    params.engagement_time_msec=data.duration;
  } else if (data.event==='page_load_timing' || data.event==='client_error') {
    if (extras!=='metric' || !(data.event==='page_load_timing'?loadBands:errorKinds).has(data.metric)) return null;
    params.mp_metric=data.metric;
  } else {
    if (!Object.hasOwn(actions,data.event) || !actions[data.event].has(data.action) || (chapterOnly.has(data.event) && !onChapter)) return null;
    const hasLanguage=data.event==='language_use' && data.action==='edition_open';
    if (extras!==(hasLanguage?'action,language':'action') || (hasLanguage&&!languageCodes.has(data.language))) return null;
    params.mp_action=data.action;
    if (hasLanguage) params.mp_edition=data.language;
  }
  // Page views without elapsed reading time are still valid session events.
  if (data.event!=='reading_active') params.engagement_time_msec=1;
  return {client_id:data.client,consent:{ad_user_data:'DENIED',ad_personalization:'DENIED'},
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
      !/(^|;\s*)__Host-mp-analytics-v4=1(;|$)/.test(headers.get('cookie')||'') ||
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
