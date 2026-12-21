import test from 'node:test';
import assert from 'node:assert/strict';
import {buildPayload,collect,origin,isPublicPage} from '../lib/analytics-collection.mjs';

const record={event:'page_view',path:'/kn/mudgala-purana/khanda-9/41/',client:'415530017.288042997',source:'search',session:1796233500,device:'pointer',browser:'new',viewport:'compact'};
const stubSecret='synthetic-not-a-google-secret';
const env={VERCEL_ENV:'production',MUDGALA_GA4_API_SECRET:stubSecret};
const headers={Origin:origin,'Sec-Fetch-Site':'same-origin','Content-Type':'application/json',Cookie:'__Host-mp-analytics-v4=1'};
const url=origin+'/api/reader-analytics/';
const req=(body=record,overrides={})=>new Request(url,{method:'POST',headers,body:JSON.stringify(body),...overrides});

test('only coarse, allowlisted website usage and session fields reach GA4',()=>{
  const {browser,viewport,...base}=record;
  assert.deepEqual(buildPayload(record),{client_id:record.client,consent:{ad_user_data:'DENIED',ad_personalization:'DENIED'},
    events:[{name:'page_view',params:{page_location:origin+record.path,mp_arrival_source:'search',
      session_id:record.session,engagement_time_msec:1,mp_device:'pointer',mp_browser_type:'new',mp_viewport:'compact',
      mp_edition:'kn',mp_khanda:9}}]});
  for(const format of ['pdf','epub']) {
    const [{name,params}]=buildPayload({...base,event:'file_download',format,scope:'9',action:'download'}).events;
    assert.equal(name,'file_download');
    assert.equal(params.file_extension,format);
    assert.equal(params.mp_file_scope,'9');
    assert.equal(params.link_url,origin+'/book/mudgala-purana-khanda-9-illustrated.'+format);
  }
  for(const [format,action,filename] of [['pdf','view','mudgala-purana-nine-khandas-kannada.pdf'],['epub','download','mudgala-purana.epub']]){
    const {params}=buildPayload({...base,event:action==='view'?'pdf_view':'file_download',format,scope:'full',action}).events[0];
    assert.deepEqual([params.mp_action,params.mp_file_scope,params.file_name,params.link_url],
      [action,'full',filename,origin+'/book/'+filename]);
  }
  for(const [event,actions] of Object.entries({chapter_open:['open'],chapter_progress:['p25','p50','p75','end'],
     audio_playback:['requested','started','paused','finished','error'],reader_control:['font_larger','individual'],
     reader_navigation:['next','verse_jump'],language_use:['list_matches','list_empty']}))
     for(const action of actions) assert.equal(buildPayload({...base,event,action}).events[0].params.mp_action,action);
  assert.equal(buildPayload({...base,event:'reading_active',duration:12000}).events[0].params.engagement_time_msec,12000);
  assert.equal(buildPayload({...base,event:'language_use',action:'edition_open',language:'kn'}).events[0].params.mp_edition,'kn');
  for(const path of [record.path+'?search=private',record.path+'#private','/api/v1/catalog.json','/kn/mudgala-purana/review/',
    '/kn/mudgala-purana/khanda-9/42/','/kn/mudgala-purana/khanda-8/01/','//other.example/',origin+'/']) assert.equal(isPublicPage(path),false,path);
  for(const extra of [{page_referrer:'https://private.invalid/'},{search_term:'private'},{source:'https://private.invalid/'},
     {country:'IN'},{ip_override:'1.2.3.4'},{name:'visitor'}, {fingerprint:'hardware'}, {client:'email@example.com'},
     {session:'1796233500'}, {session:1234}, {device:'raw browser string'},{browser:'unknown'}])
     assert.equal(buildPayload({...record,...extra}),null);
  for(const data of [{event:'audio_playback',action:'started',verse:'1.1.1'}, {event:'audio_playback',action:'started',path:'/'},
    {event:'reading_active',duration:60000},{event:'language_use',action:'edition_open',language:'unknown'},
    {event:'file_download',format:'pdf',scope:['9'],action:'view'},
    {event:'file_download',format:'epub',scope:'full',action:'view'},
    {event:'__proto__',action:'open'}]) assert.equal(buildPayload({...base,...data}),null);
});

test('collect refuses missing consent, wrong host, preview, cross-origin and oversized bodies',async()=>{
  const never=()=>assert.fail('rejected input must never reach Google');
  const attempts=[
    [req(record,{headers:{...headers,Cookie:''}}),env,403],
    [req(record,{headers:{...headers,Cookie:'__Host-mp-analytics=1'}}),env,403],
    [req(record,{headers:{...headers,Cookie:'__Host-mp-analytics-v4=0'}}),env,403],
    [req(record,{headers:{...headers,Cookie:'__Host-mp-analytics-v2=1'}}),env,403],
    [req(record,{headers:{...headers,Origin:'https://elsewhere.invalid','Sec-Fetch-Site':'cross-site'}}),env,403],
    [new Request('https://preview.vercel.app/api/reader-analytics/',{method:'POST',headers,body:JSON.stringify(record)}),env,404],
    [req(),{...env,VERCEL_ENV:'preview'},404],
    [req(),{...env,MUDGALA_GA4_API_SECRET:''},503],
    [req({...record,path:'x'.repeat(600)}),env,400],
    [req({...record,query:'do not send'}),env,400],
    [new Request(url),env,405],
  ];
  for(const [r,e,status] of attempts){const response=await collect(r,e,never);assert.equal(response.status,status);assert.match(response.headers.get('Cache-Control'),/no-store/);}
});

test('collector sends only country and category, drops raw metadata and fails closed',async()=>{
  let called=0;
  const capture=async (u,init)=>{
    called++;
    assert.equal(u.origin,'https://www.google-analytics.com');
    assert.equal(u.pathname,'/mp/collect');
    assert.equal(u.searchParams.get('api_secret'),stubSecret);
    assert.equal(u.searchParams.get('measurement_id'),'G-FDTSHSY188');
    assert.deepEqual(init.headers,{'Content-Type':'application/json'});
    assert.deepEqual(JSON.parse(init.body),buildPayload(record,'IN'));
    return new Response(null,{status:204});
  };
  const response=await collect(req(record,{headers:{...headers,Referer:'https://private.example/?q=hide','X-Forwarded-For':'1.2.3.4','X-Vercel-IP-Country':'IN','X-Vercel-IP-City':'hidden'}}),env,capture);
  assert.equal(response.status,204); assert.equal(called,1);
  assert.equal((await collect(req(),env,async()=>new Response(null,{status:429}))).status,502);
  assert.equal((await collect(req(),env,async()=>{throw new Error('never echo');})).status,502);
});

test('published locale vocabulary is supported without forwarding raw metadata',()=>{
  const {browser,viewport,...base}=record;
  const editions=['kn','mr','gu','sa','en','hi','fr','ta','te','ru','zh','ar','ml','as','or','es','de','pt','ja'];
  for(const locale of editions){
    const path=`/${locale}/mudgala-purana/khanda-1/1/`;
    const {params}=buildPayload({...record,path}).events[0];
    assert.equal(params.mp_edition,locale);
    assert.equal(params.mp_khanda,1);
    assert.equal(params.mp_viewport,'compact');
    for (const [event,specific] of [['chapter_open',{action:'open'}],
      ['audio_playback',{action:'finished'}],['reading_active',{duration:5000}]])
      assert.equal(buildPayload({...base,path,event,...specific}).events[0].params.mp_edition,locale);
    assert.equal(buildPayload({...base,event:'language_use',action:'edition_open',language:locale}).events[0].params.mp_edition,locale);
  }
  for(const path of ['/api/v1/editions/en.json','/en/mudgala-purana/khanda-1/1/?x=1',
    '/en/mudgala-purana/khanda-1/1/#verse','/xx/mudgala-purana/khanda-1/1/',
    '/ja/mudgala-purana/khanda-9/42/','/ja/mudgala-purana/khanda-9/01/'])
    assert.equal(buildPayload({...record,path}),null,path);
  for (const extra of [{viewport:390},{deviceModel:'iPhone'},{errorMessage:'raw content'},{stack:'trace'},{ip:'1.2.3.4'}])
    assert.equal(buildPayload({...record,...extra}),null);
  for (const [event,metric] of [['page_load_timing','1_to_3s'],['client_error','resource_error']])
    assert.equal(buildPayload({...base,event,metric}).events[0].params.mp_metric,metric);
  for (const [event,metric] of [['page_load_timing',1234],['client_error','ReferenceError: private'],['client_error','over_10s']])
    assert.equal(buildPayload({...base,event,metric}),null);
  for (const [event,format,action] of [['file_download','pdf','view'],['pdf_view','epub','view'],['pdf_view','pdf','download']])
    assert.equal(buildPayload({...base,event,format,action,scope:'full'}),null);
});
