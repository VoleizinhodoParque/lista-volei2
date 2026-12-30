-- Lista pessoas com mais de uma inscrição na mesma data. Não altera nada.
-- kept_id é a inscrição que fix_duplicate_signups.sql mantém.
SELECT
    game_date,
    user_id,
    min(name) AS name,
    count(*) AS signups,
    (array_agg(id ORDER BY registration_time, id))[1] AS kept_id
FROM registration
GROUP BY game_date, user_id
HAVING count(*) > 1
ORDER BY game_date, user_id;
