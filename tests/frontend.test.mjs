import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';
import {webcrypto} from 'node:crypto';
const source=fs.readFileSync(new URL('../app.js',import.meta.url),'utf8');
function page(fetch){const elements=new Map();const get=id=>{if(!elements.has(id))elements.set(id,{value:'',textContent:'',className:'',disabled:false,checked:false,focus(){},style:{}});return elements.get(id);};const context=vm.createContext({document:{getElementById:get},window:{addEventListener(){},COLLECTION_CONFIG:{endpoint:'https://test'}},COLLECTION_CONFIG:{endpoint:'https://test'},crypto:webcrypto,Blob,FormData,AbortController,setTimeout,clearTimeout,fetch,URL});vm.runInContext(source,context);get('consent').checked=true;vm.runInContext(`common={session:crypto.randomUUID(),first_name:'Ana',last_name:'García',age:30,sex:'M',nationality:'Espanola',accent:'Madrileno',device:'micro',conditions:'sala',session_date:'2026-11-16'};for(let p=0;p<2;p++)for(let t=0;t<2;t++)recordings[p][t]={id:crypto.randomUUID(),recorded_at:'2026-11-16T12:00:00Z',blob:new Blob(['audio']),saved:false};`,context);return {context,get};}
test('formulario público: cuatro tomas con datos y sin invitación',async()=>{const sent=[];const {context,get}=page(async(url,options)=>{sent.push(JSON.parse(options.body.get('metadata')));assert.equal(options.headers,undefined);return Response.json({saved:true,id:sent.at(-1).id,count:sent.length,complete:sent.length===4});});await vm.runInContext('submitAll()',context);assert.equal(sent.length,4);assert.deepEqual(sent.map(x=>[x.phrase_id,x.take]),[['a',1],['a',2],['b',1],['b',2]]);assert.ok(sent.every(x=>x.first_name==='Ana'&&x.consent));assert.match(get('msg').textContent,/enviadas correctamente/);});
test('reintento conserva ID y no reenvía tomas confirmadas',async()=>{const ids=[];let count=0;const {context,get}=page(async(url,options)=>{ids.push(JSON.parse(options.body.get('metadata')).id);count++;if(count===2)throw Error('Red');return Response.json({saved:true,id:ids.at(-1),count:count-1,complete:count===5});});await vm.runInContext('submitAll()',context);assert.match(get('msg').textContent,/incompleto/);await vm.runInContext('submitAll()',context);assert.match(get('msg').textContent,/enviadas correctamente/);assert.equal(ids.length,5);assert.equal(ids[1],ids[2]);assert.equal(ids.filter(x=>x===ids[0]).length,1);});
test('no envía sin consentimiento',async()=>{let calls=0;const {context,get}=page(async()=>{calls++;return Response.json({saved:true});});get('consent').checked=false;await vm.runInContext('submitAll()',context);assert.equal(calls,0);});
test('HTML conserva frases e instrucciones originales y no pide códigos',()=>{const html=fs.readFileSync(new URL('../index.html',import.meta.url),'utf8');assert.match(html,/Buenos días soy/);assert.match(html,/y esto es una prueba de reconocimiento de voz/);assert.match(html,/y esta grabación se utiliza para otra comprobación del sistema/);assert.match(html,/Espera un momento en silencio/);assert.match(html,/Privacidad y tratamiento de datos/);assert.doesNotMatch(html,/Tu invitación privada|Tu código de participante|CLOUD_NAME|studyLink|scriptType|forgetLink|Participación en varios días|Frases del estudio/);});

test('cuatro respuestas por archivo sin cierre de sesión no dan éxito',async()=>{
 const {context,get}=page(async(url,options)=>Response.json({saved:true,id:JSON.parse(options.body.get('metadata')).id,count:3,complete:false}));
 await vm.runInContext('submitAll()',context);assert.match(get('msg').textContent,/incompleto/);
});

test('las dos frases llevan nombre y apellido y cada sesión es independiente',()=>{
 const {context,get}=page();
 const values={nombre:'  María ',apellido:' García ',edad:'30',sexo:'M',nac:'Espanola',acento:'Madrileno'};
 for(const [key,value] of Object.entries(values))get('f_'+key).value=value;
 vm.runInContext('updatePhrases()',context);
 for(const id of ['ph1','ph2'])assert.equal(get(id).textContent,'María García');
 const first=vm.runInContext('metadata()',context);
 const next=vm.runInContext('metadata()',context);
 assert.equal(first.script,'original');
 assert.equal(first.first_name,'María');
 assert.equal(first.last_name,'García');
 assert.ok(first.study_id && first.session);
 assert.notEqual(first.study_id,next.study_id);
 assert.notEqual(first.session,next.session);
 assert.equal(vm.runInContext('sessionDate(new Date(2026,0,9,23,59))',context),'2026-01-09');
 assert.equal(vm.runInContext('sessionDate(new Date(2026,0,10,0,1))',context),'2026-01-10');
});
