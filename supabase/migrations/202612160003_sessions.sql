-- Aplicar después de la versión 2. Conserva todas las filas e identificadores anteriores.
begin;
create or replace function public.reserve_public_voice_take(p_meta jsonb,p_sha text,p_filename text,p_bytes bigint)
returns jsonb language plpgsql security definer set search_path=public as $$
declare settings voice_collection_settings; old voice_takes; sibling voice_takes; result voice_takes;
begin
 select * into settings from voice_collection_settings where id=true for update;
 if not found or not settings.enabled then raise exception 'Collection unavailable'; end if;
 if p_bytes<44 or p_bytes>8000000 or p_filename !~ '^[A-Za-z0-9_-]+[.]wav$' or length(p_filename)>255 then raise exception 'Invalid file'; end if;
 if p_meta->>'consent' is distinct from 'true' or coalesce(p_meta->>'protocol_version','') not in ('2-public-original-phrases','3-public-original','3-public-neutral') then raise exception 'Invalid protocol'; end if;
 select * into old from voice_takes where id=(p_meta->>'id')::uuid;
 if found then
  if old.invite_hash is not null or old.sha256<>p_sha or old.metadata<>p_meta or old.object_path<>p_filename or old.size_bytes<>p_bytes then raise exception 'Take conflict'; end if;
  return to_jsonb(old);
 end if;
 if exists(select from voice_takes where session=(p_meta->>'session')::uuid and sha256=p_sha)
 then raise exception 'Duplicate recording'; end if;
 if (select coalesce(sum(size_bytes),0) from voice_takes)+p_bytes>settings.max_total_bytes or
    (select count(*) from voice_takes where received_at>=date_trunc('day',now()))>=settings.max_takes_per_day then raise exception 'Collection unavailable'; end if;
 select * into sibling from voice_takes where session=(p_meta->>'session')::uuid limit 1;
 if found and (sibling.invite_hash is not null or
    (sibling.metadata - array['id','phrase_id','take','recorded_at','seconds','sample_rate','active_seconds','dynamic_range_db','clipped_percent']) is distinct from
    (p_meta - array['id','phrase_id','take','recorded_at','seconds','sample_rate','active_seconds','dynamic_range_db','clipped_percent'])) then raise exception 'Session conflict'; end if;
 insert into voice_takes(id,session,phrase_id,take,sha256,metadata,object_path,size_bytes)
 values((p_meta->>'id')::uuid,(p_meta->>'session')::uuid,p_meta->>'phrase_id',(p_meta->>'take')::integer,p_sha,p_meta,p_filename,p_bytes) returning * into result;
 return to_jsonb(result);
end $$;
revoke all on function public.reserve_public_voice_take(jsonb,text,text,bigint) from public,anon,authenticated;
grant execute on function public.reserve_public_voice_take(jsonb,text,text,bigint) to service_role;

create or replace function public.confirm_voice_take(p_id uuid,p_digest text)
returns jsonb language plpgsql security definer set search_path=public as $$
declare sid uuid; n integer;
begin
 select session into strict sid from voice_takes where id=p_id and sha256=p_digest;
 perform pg_advisory_xact_lock(hashtextextended(sid::text,0));
 update voice_takes set status='complete' where id=p_id and sha256=p_digest;
 if not found then raise exception 'Missing reservation'; end if;
 select count(distinct (phrase_id,take)) into n from voice_takes where session=sid and status='complete';
 return jsonb_build_object('count',n);
end $$;
revoke all on function public.confirm_voice_take(uuid,text) from public,anon,authenticated;
grant execute on function public.confirm_voice_take(uuid,text) to service_role;
commit;
