# Lista de Vôlei

Site para se inscrever na lista dos jogos de vôlei.

## Testes

Os testes precisam do Postgres, porque o SQLite não reproduz inscrições simultâneas. Com o Docker instalado:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
docker compose up -d --wait db
.venv/bin/pytest
```

O banco `volei_test` é criado automaticamente. Para usar outro, defina `TEST_DATABASE_URL`. As tabelas são apagadas a cada teste, por isso o nome do banco precisa terminar em `_test`.

## Publicar a restrição de inscrição única

O app não altera tabelas existentes, então este passo é manual e feito uma única vez. É preciso ter o `psql` e a variável `DATABASE_URL` do banco de produção.

1. Faça backup do banco:

   ```bash
   pg_dump "$DATABASE_URL" -Fc -f backup.dump
   ```

   Se aparecer `server version mismatch`, seu `pg_dump` é mais antigo que o servidor. Use o do Docker, trocando `16` pela versão do servidor:

   ```bash
   docker run --rm --network host postgres:16-alpine pg_dump "$DATABASE_URL" -Fc > backup.dump
   ```

   Só continue se este comando listar a tabela `registration`:

   ```bash
   docker run --rm -i postgres:16-alpine pg_restore --list < backup.dump
   ```

2. Publique o código novo longe do meio-dia. Enquanto a versão antiga estiver no ar, duplicatas ainda podem surgir.

3. Veja quem tem inscrição duplicada:

   ```bash
   psql "$DATABASE_URL" -f scripts/find_duplicate_signups.sql
   ```

   As datas listadas terão as posições recalculadas, e alguém confirmado pode ir para a lista de espera. Avise as pessoas afetadas.

4. Remova as duplicatas e crie a restrição. Se algo falhar, nada é alterado:

   ```bash
   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fix_duplicate_signups.sql
   ```

5. Repita a consulta do passo 3, que não deve listar ninguém, e confirme que `uq_registration_user_game_date` aparece em:

   ```bash
   psql "$DATABASE_URL" -c '\d registration'
   ```

**Para desfazer:** volte o código e, se necessário, remova a restrição:

```bash
psql "$DATABASE_URL" -c 'ALTER TABLE registration DROP CONSTRAINT uq_registration_user_game_date'
```

As inscrições removidas só podem ser recuperadas pelo backup.
