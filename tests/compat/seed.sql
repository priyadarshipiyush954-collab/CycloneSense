-- Isolated synthetic track only.
DO $$
DECLARE src uuid; snap uuid; storm uuid; obs uuid;
BEGIN
  INSERT INTO data_sources(code,provider,product,scope,classification,method,schema_name,data_types)
    VALUES ('synthetic','Local fixture','Synthetic track','Test only','synthetic','fixture','demo','points')
    RETURNING id INTO src;
  INSERT INTO source_snapshots(source_id,checksum,content_type,received_at)
    VALUES(src,encode(sha256(convert_to('[[179,0],[-179,0]]','UTF8')),'hex'),'application/json',now()) RETURNING id INTO snap;
  INSERT INTO feed_health(source_id,last_attempt,last_success,snapshot_id,complete,policy)
    VALUES(src,now(),now(),snap,true,'fixture');
  INSERT INTO storms(source_id,external_id,name,basin) VALUES(src,'TEST','Synthetic dateline','TEST') RETURNING id INTO storm;
  FOR i IN 0..1 LOOP
    INSERT INTO observations(storm_id,snapshot_id,record_key,fingerprint,source_ref,observed_at,accepted_at,lat,lon,qc)
      VALUES(storm,snap,i::text,md5(i::text),'test','2020-01-01 00:00:00+00'::timestamptz + i * interval '6 hours',
      now(),0,179-358*i,'synthetic') RETURNING id INTO obs;
    INSERT INTO snapshot_observations VALUES(snap,obs);
  END LOOP;
END $$;
