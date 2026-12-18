// PostgreSQL desechable local. No utiliza las credenciales ni el proyecto alojado.
const {PGlite} = require('@electric-sql/pglite');
const {readFileSync,readdirSync} = require('node:fs');
const {randomUUID,createHash} = require('node:crypto');
const assert = require('node:assert/strict');

async function run(){
 const db = new PGlite();
 try {
  await db.exec(`create role anon; create role authenticated; create role service_role;
   create schema storage;
   create table storage.buckets(id text primary key,name text,public boolean,file_size_limit bigint,allowed_mime_types text[]);
   create table storage.objects(id uuid primary key,bucket_id text,name text);`);
  const dir='supabase/migrations/';
  for(const name of readdirSync(dir).filter(n=>n.endsWith('.sql')).sort()){
   await db.exec(readFileSync(dir+name,'utf8'));
  }
  const session=randomUUID(),study_id=randomUUID();
  const reserve=(meta,sha)=>db.query('select public.reserve_public_voice_take($1::jsonb,$2,$3,204800) as row',
    [JSON.stringify(meta),sha,'test_'+meta.id+'.wav']);
  const confirm=(meta,sha)=>db.query('select public.confirm_voice_take($1,$2) as result',[meta.id,sha]);
  for(let i=0;i<4;i++){
   const meta={session,study_id,consent:true,age:30,id:randomUUID(),phrase_id:i<2?'a':'b',
    protocol_version:'3-public-neutral',take:1+i%2,active_seconds:4+i/10,sample_rate:48000};
   const sha=createHash('sha256').update(meta.id).digest('hex');
   assert.equal((await reserve(meta,sha)).rows[0].row.status,'pending');
   assert.equal((await confirm(meta,sha)).rows[0].result.count,i+1);
   assert.equal((await confirm(meta,sha)).rows[0].result.count,i+1);
   assert.equal((await reserve(meta,sha)).rows[0].row.status,'complete');
   if(i===0){
    await assert.rejects(reserve({...meta,id:randomUUID(),take:2},sha),/Duplicate recording/);
    await assert.rejects(reserve({...meta,id:randomUUID(),take:2,age:31},'different'),/Session conflict/);
    await assert.rejects(confirm(meta,'wrong'),/no rows|missing reservation/i);
   }
  }
  const legacy={id:randomUUID(),session:randomUUID(),consent:true,age:17,phrase_id:'a',take:1,
    protocol_version:'2-public-original-phrases'};
  assert.equal((await reserve(legacy,'legacy')).rows[0].row.status,'pending');
  const audit=await db.exec(readFileSync('scripts/audit_sessions.sql','utf8'));
  assert.equal(audit[0].rows.length,2);
  assert.ok(audit[0].rows.some(r=>r.age_review));
  await db.exec('set role anon');
  await assert.rejects(db.query('select * from public.voice_takes'),/permission denied/);
  await assert.rejects(confirm(legacy,'legacy'),/permission denied/);
  console.log('OK · migraciones 1–3, cuatro tomas, reintentos, duplicados, auditoría y rol anónimo');
 } finally {await db.close();}
}
run().catch(error=>{console.error(error.message);process.exitCode=1;});
