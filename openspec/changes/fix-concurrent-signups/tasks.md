# Tasks

## 1. Testes e reprodução do problema

- [x] 1.1 Criar `requirements-dev.txt` com `pytest` e verificar que a instalação termina sem erros
- [x] 1.2 Configurar os testes com um banco Postgres separado e verificar que eles se recusam a rodar se o nome do banco não terminar em `_test`
- [x] 1.3 Escrever o teste de 30 inscrições simultâneas em uma lista vazia e confirmar que ele falha com o código atual; se não falhar, registrar o resultado e rever o diagnóstico antes de continuar
- [x] 1.4 Documentar no `README.md` como iniciar o Postgres e rodar os testes, e verificar que os comandos funcionam como escritos

## 2. Lock por data

- [x] 2.1 Criar a função auxiliar do advisory lock e verificar por teste que a mesma data espera, datas diferentes não esperam e o SQLite é ignorado
- [x] 2.2 Usar o lock em `/register` antes de qualquer leitura, remover `with_for_update()` e verificar que o teste da tarefa 1.3 passa
- [x] 2.3 Usar o lock em `/cancel` da mesma forma e verificar por teste o cancelamento simultâneo a uma inscrição
- [x] 2.4 Cobrir com testes os demais cenários de limites, posições e promoção de `specs/game-signup/spec.md` e verificar que todos passam

## 3. Restrição única

- [x] 3.1 Adicionar `uq_registration_user_game_date` ao modelo `Registration` e verificar que o banco recusa uma segunda inscrição da mesma pessoa na mesma data
- [x] 3.2 Tratar `IntegrityError` em `/register` e verificar por teste que uma duplicata mostra "Você já está inscrito para este dia" e outras falhas mantêm o erro genérico
- [x] 3.3 Testar envios simultâneos da mesma pessoa e inscrições em datas diferentes, e verificar que os dois cenários da spec passam

## 4. Script para produção

- [x] 4.1 Criar a consulta que lista duplicatas e verificar o resultado em um banco de teste com duplicatas
- [x] 4.2 Criar o script SQL transacional de limpeza, recálculo e restrição, e verificar que ele mantém a inscrição mais antiga, só altera as datas afetadas e não aplica nada em caso de erro
- [x] 4.3 Documentar no `README.md` a ordem de publicação, a verificação e o rollback, e verificar o passo a passo no banco de teste

## 5. Verificação final

- [x] 5.1 Rodar a suíte completa 10 vezes seguidas e verificar que não há falhas intermitentes

## Workflow follow-up

- Fazer backup, publicar fora do horário de pico e executar o script em produção, conforme `design.md`.
- Confirmar em produção que a restrição existe e que não há duplicatas.
- Arquivar a mudança depois da publicação.
