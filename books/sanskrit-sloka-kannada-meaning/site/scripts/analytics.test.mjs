import test from 'node:test';
import assert from 'node:assert/strict';
import {buildPayload,collect,origin,isPublicPage} from '../lib/analytics-collection.mjs';

const record={event:'page_view',path:'/kn/mudgala-purana/khanda-9/41/',client:'415530017.288042997',source:'search'};
const stubSecret='synthetic-not-a-google-secret';
const env={VERCEL_ENV:'production',MUDGALA_GA4_API_SECRET:stubSecret};
const headers={Origin:origin,'Sec-Fetch-Site':'same-origin','Content-Type':'application/json',Cookie:'__Host-mp-analytics-v2=1'};
const url=origin+'/api/reader-analytics/';
const req=(body=record,overrides={})=>new Request(url,{method:'POST',headers,body:JSON.stringify(body),...overrides});

test('send exactly two allowlisted event shapes with advertising denied',()=>{
  assert.deepEqual(buildPayload(record),{client_id:record.client,consent:{ad_user_data:'DENIED',ad_personalization:'DENIED'},
    events:[{name:'page_view',params:{page_location:origin+record.path,mp_arrival_source:'search'}}]});
  for(const format of ['pdf','epub']) {
    const [{name,params}]=buildPayload({...record,event:'file_download',format}).events;
    assert.equal(name,'file_download');
    assert.equal(params.file_extension,format);
    assert.match(params.link_url,new RegExp('^https://mudgalapurana\\.com/book/[a-z0-9.-]+\\.'+format+'$'));
  }
  for(const path of [record.path+'?search=private',record.path+'#private','/api/v1/catalog.json','/kn/mudgala-purana/review/',
    '/kn/mudgala-purana/khanda-9/42/','/kn/mudgala-purana/khanda-8/01/','//other.example/',origin+'/']) assert.equal(isPublicPage(path),false,path);
  for(const more of [{page_referrer:'https://private.invalid/'},{search_term:'private'},{source:'https://private.invalid/'},{country:'IN'},{ip_override:'1.2.3.4'},
    {client:'email@example.com'},{event:'session_start'},{event:'file_download',format:'docx'}]) assert.equal(buildPayload({...record,...more}),null);
});

test('collect refuses missing consent, wrong host, preview, cross-origin and oversized bodies',async()=>{
  const never=()=>assert.fail('rejected input must never reach Google');
  const attempts=[
    [req(record,{headers:{...headers,Cookie:''}}),env,403],
    [req(record,{headers:{...headers,Cookie:'__Host-mp-analytics=1'}}),env,403],
    [req(record,{headers:{...headers,Cookie:'__Host-mp-analytics-v2=0'}}),env,403],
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
