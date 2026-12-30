-- Remove inscrições duplicadas, recalcula as datas afetadas e cria a restrição
-- única. Tudo em uma transação: se algo falhar, nada é aplicado.
-- Antes de executar, faça backup e revise find_duplicate_signups.sql.
BEGIN;

LOCK TABLE registration IN ACCESS EXCLUSIVE MODE;

CREATE TEMP TABLE affected_dates ON COMMIT DROP AS
SELECT DISTINCT game_date
FROM registration
GROUP BY game_date, user_id
HAVING count(*) > 1;

-- Mantém a inscrição mais antiga de cada pessoa por data
DELETE FROM registration r
USING (
    SELECT id, row_number() OVER (
        PARTITION BY game_date, user_id ORDER BY registration_time, id
    ) AS n
    FROM registration
) ranked
WHERE r.id = ranked.id AND ranked.n > 1;

-- Os 22 primeiros ficam confirmados; os demais vão para a espera
UPDATE registration r
SET status = CASE WHEN ranked.n <= 22 THEN 'CONFIRMADO' ELSE 'LISTA_ESPERA' END,
    position = CASE WHEN ranked.n <= 22 THEN ranked.n ELSE ranked.n - 22 END
FROM (
    SELECT id, row_number() OVER (
        PARTITION BY game_date ORDER BY registration_time, id
    ) AS n
    FROM registration
    WHERE game_date IN (SELECT game_date FROM affected_dates)
) ranked
WHERE r.id = ranked.id;

ALTER TABLE registration
    ADD CONSTRAINT uq_registration_user_game_date UNIQUE (user_id, game_date);

COMMIT;
