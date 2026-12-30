# Design

## Context

Motivação em `proposal.md`; comportamento esperado em `specs/game-signup/spec.md`.

- `/register` e `/cancel` usam `SELECT ... FOR UPDATE` nas inscrições da data. Em `READ COMMITTED`, isso não bloqueia novas linhas nem as revela a uma consulta que já estava esperando. Com a lista vazia, nada é bloqueado.
- `status` e `position` são gravados em cada inscrição, então uma leitura desatualizada gera dados errados.
- Produção usa Postgres. O desenvolvimento pode usar SQLite, que ignora `FOR UPDATE`.
- Não há ferramenta de migração: `create_all()` cria tabelas novas, mas não altera as existentes.
- O `Procfile` usa `gunicorn` com a configuração padrão (um pedido por vez); o `Dockerfile` usa `flask run`, com threads. A correção não deve depender dessa escolha.

## Goals / Non-Goals

**Goals:**

- Garantir a correção com qualquer número de threads, workers ou instâncias.
- Manter a mudança pequena e sem tabelas novas.

**Non-Goals:**

- Garantir limites de vagas sob concorrência no SQLite.
- Adotar uma ferramenta de migração.
- Deixar de gravar `status` e `position`.

## Decisions

### 1. Advisory lock por data

`/register` e `/cancel` chamam `pg_advisory_xact_lock(<namespace>, <data como inteiro>)` antes de qualquer leitura. O namespace é uma constante do app; a data vem de `date.toordinal()`.

- O lock é solto no commit ou rollback, inclusive em caso de erro.
- A leitura seguinte é um novo comando, portanto enxerga tudo o que foi confirmado antes.
- Datas diferentes não se bloqueiam.
- As duas rotas usam a mesma função auxiliar, que não faz nada fora do Postgres.
- O `with_for_update()` é removido, pois deixa de ser necessário.
- `registration_time` continua sendo definido depois do lock, para que a ordem dos horários acompanhe a das posições.

Alternativas:

- **Tabela `Game` com uma linha por data:** útil para configurar cada jogo, o que não está previsto. Exige mais código.
- **`SERIALIZABLE` com novas tentativas:** gera muitas repetições no pico.
- **Lock na aplicação:** não funciona com vários processos ou instâncias.

### 2. Restrição única como rede de segurança

`Registration` recebe `UNIQUE (user_id, game_date)`, com o nome `uq_registration_user_game_date`. Ela protege contra duplicatas mesmo que algum código futuro não use o lock, e também funciona no SQLite.

Em um `IntegrityError`, a rota faz rollback e consulta de novo. Se a inscrição existir, mostra "Você já está inscrito para este dia"; caso contrário, mantém o erro genérico. Isso evita confundir a duplicata com outras falhas de integridade.

### 3. Limpeza e restrição na mesma transação

Um script SQL versionado bloqueia a tabela para escrita, remove duplicatas, recalcula as datas afetadas e cria a restrição. Se algo falhar, nada é aplicado.

- Mantém a inscrição mais antiga de cada pessoa por data (`registration_time`, depois `id`).
- Recalcula só as datas que tinham duplicatas: as 22 primeiras ficam confirmadas e as demais vão para a espera.

Alternativa: executar isso ao iniciar o app. Foi descartada porque apagaria dados sem revisão.

### 4. Testes no Postgres real

Os testes usam `pytest` e threads, com um banco separado no Postgres do `docker-compose`. Eles se recusam a rodar se o nome do banco não terminar em `_test`, para nunca apagar dados reais. O SQLite não reproduz o problema.

## Risks / Trade-offs

- [Uma transação lenta atrasa as demais da mesma data] → A transação é curta e não faz chamadas externas.
- [Durante o deploy, uma instância antiga não respeita o lock] → Publicar fora do horário de pico, longe do meio-dia.
- [Recalcular uma data pode passar um confirmado para a espera] → Revisar a consulta de duplicatas antes de executar o script e avisar as pessoas afetadas.
- [Uma nova rota pode alterar inscrições sem o lock] → Usar a mesma função auxiliar; a restrição ainda impede duplicatas.

## Migration Plan

1. Fazer backup do banco.
2. Publicar o código fora do horário de pico.
3. Consultar as duplicatas e revisar as datas afetadas.
4. Executar o script SQL.
5. Confirmar que a restrição existe e que não há duplicatas.

**Rollback:** voltar o código e, se necessário, remover a restrição com `ALTER TABLE registration DROP CONSTRAINT uq_registration_user_game_date`. As duplicatas removidas só voltam pelo backup.
