SELECT s.id, COALESCE(NULLIF(s.name,''),NULLIF(s.title,''),s.id), s.updated_at, s.source,
       t.status, COALESCE(t.completed_at,t.started_at,s.updated_at),
       CASE WHEN t.status='inProgress' THEN (
           SELECT MAX(COALESCE(completed_at_ms, started_at_ms, created_at_ms))
           FROM hist.thread_items WHERE thread_id=s.id AND turn_id=t.turn_id
       ) END, t.turn_id, CASE WHEN t.status='inProgress' THEN s.rollout_path END,
       s.cwd, s.project_id, (SELECT p.name FROM projects p WHERE p.id=s.project_id)
FROM threads s LEFT JOIN hist.thread_turns t ON t.rowid=(
    SELECT v.rowid FROM hist.thread_turns v WHERE v.thread_id=s.id
    ORDER BY v.rollout_ordinal DESC LIMIT 1)
WHERE NOT s.archived AND (s.updated_at >= ?1 OR s.id IN (
    SELECT thread_id FROM hist.thread_turns WHERE status='inProgress'))
