# Proposal

## Why

Quando várias pessoas se inscrevem ao mesmo tempo, a lista pode passar de 22 confirmados, repetir posições ou registrar a mesma pessoa duas vezes. O pico acontece ao meio-dia, na abertura da lista, justamente quando a ordem de chegada mais importa.

O bloqueio atual protege apenas inscrições já gravadas, não as que estão sendo inseridas. O problema foi identificado por leitura do código e ainda não foi reproduzido. Ele exige pedidos simultâneos, o que depende de como o servidor roda em produção.

## What Changes

- Inscrições e cancelamentos da mesma data passam a ser processados um por vez.
- O banco passa a recusar uma segunda inscrição da mesma pessoa na mesma data.
- Quem tentar se inscrever de novo, mesmo com clique duplo, vê "Você já está inscrito para este dia".
- Duplicatas já existentes em produção são removidas antes de a restrição ser criada.
- O projeto ganha testes automatizados de concorrência no Postgres.

Fora do escopo:

- A divergência entre o horário de fechamento exibido (19h) e o aplicado (21h).
- Funções de organizador, como cancelar um jogo ou mudar o número de vagas.

## Capabilities

### New Capabilities

- `game-signup`: inscrição e cancelamento em um jogo, incluindo limites de vagas, ordem, lista de espera e promoção.

### Modified Capabilities

Nenhuma.

## Impact

- **Código:** rotas `/register` e `/cancel` em `app.py`; modelo `Registration` em `models.py`.
- **Banco:** nova restrição única em `registration`, aplicada manualmente em produção.
- **Dependências:** `pytest`, apenas para desenvolvimento.
- **Usuários:** nenhuma mudança de tela.
