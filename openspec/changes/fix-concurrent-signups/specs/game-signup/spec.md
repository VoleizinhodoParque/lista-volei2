# Spec Delta

## Purpose

Permite que jogadores entrem e saiam da lista de um jogo, mantendo os limites de vagas e a ordem corretos mesmo com muitas pessoas usando o sistema ao mesmo tempo.

## ADDED Requirements

### Requirement: Limites de vagas
O sistema SHALL manter, para cada data de jogo, no máximo 22 inscrições confirmadas e 50 na lista de espera, inclusive quando houver pedidos simultâneos.

#### Scenario: Abertura da lista com muitos pedidos
- **GIVEN** uma lista aberta e vazia
- **WHEN** 30 pessoas diferentes se inscrevem ao mesmo tempo
- **THEN** 22 ficam confirmadas e 8 ficam na lista de espera

#### Scenario: Disputa pela última vaga
- **GIVEN** uma lista aberta com 21 confirmados e a lista de espera vazia
- **WHEN** duas pessoas se inscrevem ao mesmo tempo
- **THEN** uma fica confirmada na posição 22 e a outra fica na posição 1 da lista de espera

#### Scenario: Lista completa
- **GIVEN** uma lista aberta com 22 confirmados e 50 na lista de espera
- **WHEN** outra pessoa tenta se inscrever
- **THEN** a inscrição é recusada com a mensagem "Todas as vagas preenchidas"

### Requirement: Uma inscrição por pessoa e data
O sistema SHALL aceitar no máximo uma inscrição de cada pessoa por data de jogo.

#### Scenario: Envio repetido
- **GIVEN** uma pessoa sem inscrição em uma lista aberta
- **WHEN** ela envia vários pedidos de inscrição ao mesmo tempo
- **THEN** existe apenas uma inscrição dela na data
- **AND** os demais pedidos recebem a mensagem "Você já está inscrito para este dia"

#### Scenario: Datas diferentes
- **GIVEN** duas listas abertas, para datas diferentes
- **WHEN** a mesma pessoa se inscreve nas duas
- **THEN** as duas inscrições são aceitas

### Requirement: Posições únicas e contínuas
O sistema SHALL numerar as inscrições de cada lista, principal e de espera, a partir de 1, sem posições repetidas nem lacunas, após cada inscrição ou cancelamento.

#### Scenario: Inscrições simultâneas
- **GIVEN** uma lista aberta e vazia
- **WHEN** 30 pessoas diferentes se inscrevem ao mesmo tempo
- **THEN** as posições vão de 1 a 22 na lista principal e de 1 a 8 na lista de espera

#### Scenario: Cancelamento no meio da lista
- **GIVEN** uma lista aberta com 10 confirmados
- **WHEN** a pessoa na posição 4 cancela
- **THEN** os 9 confirmados restantes ocupam as posições de 1 a 9, na mesma ordem

### Requirement: Promoção da lista de espera
Quando um confirmado cancela, o sistema SHALL promover a primeira pessoa da lista de espera, sem deixar vaga aberta enquanto houver alguém esperando.

#### Scenario: Cancelamento de um confirmado
- **GIVEN** uma lista aberta com 22 confirmados e 3 na lista de espera
- **WHEN** um confirmado cancela
- **THEN** a primeira pessoa da espera fica confirmada na posição 22
- **AND** as outras duas ocupam as posições 1 e 2 da espera

#### Scenario: Cancelamento e inscrição simultâneos
- **GIVEN** uma lista aberta com 22 confirmados e a lista de espera vazia
- **WHEN** um confirmado cancela ao mesmo tempo em que outra pessoa se inscreve
- **THEN** a lista termina com 22 confirmados e a lista de espera vazia
