-- Solo lectura. Ejecutar en el editor SQL del proyecto privado.
-- Las discrepancias de objetos requieren revisar el objeto y su SHA antes de confirmar.
with summary as (
 select t.session, min(t.received_at) as first_received,
 count(*) filter (where t.status='complete') as confirmed,
 count(*) filter (where t.status='pending') as pending,
 count(distinct t.sha256) as different_files,
 count(o.id) as objects,
 bool_or(coalesce((t.metadata->>'age')::int,0)<18) as age_review,
 bool_or(t.received_at + interval '2 years' <= now()) as retention_due
 from public.voice_takes t
 left join storage.objects o on o.bucket_id='voice-recordings' and o.name=t.object_path
 group by t.session
)
select * from summary
where confirmed<>4 or pending>0 or different_files<>4 or objects<>4 or age_review or retention_due
order by first_received;

select count(*) as unlisted_objects from storage.objects o
left join public.voice_takes t on t.object_path=o.name
where o.bucket_id='voice-recordings' and t.id is null;
