# Replica Staleness Read Balancer

Roteia consultas de leitura para replicas de banco de dados, excluindo
qualquer replica cujo atraso de replicacao (lag) exceda a tolerancia de
staleness configurada, e escolhe a replica elegivel mais atualizada —
o problema classico de escalar leituras com replicas assincronas sem
servir dados obsoletos demais para o caso de uso.

## Funcionalidades

- `update_replica_lag(replica_id, lag_seconds)`: atualiza o lag
  conhecido de uma replica.
- `eligible_replicas()`: lista as replicas cujo lag esta dentro da
  tolerancia configurada.
- `pick_replica()`: retorna a replica elegivel com menor lag (mais
  atualizada), ou `None` se nenhuma replica estiver dentro da
  tolerancia — sinal para o chamador cair de volta ao primario.
- `remove_replica(replica_id)` / `replica_lag(replica_id)`: gerencia e
  consulta o estado das replicas.

## Problema resolvido

Escalar leituras distribuindo-as entre multiplas replicas de um banco
de dados e uma tecnica padrao, mas replicas assincronas sempre tem
algum atraso em relacao ao primario — e esse atraso pode variar ao
longo do tempo (um pico de escrita pode fazer uma replica atrasar
temporariamente). Rotear uma leitura para uma replica atrasada demais
pode retornar dados obsoletos de forma inaceitavel para o caso de uso
(ex: um usuario que acabou de atualizar seu perfil vendo a versao
antiga). Este balanceador resolve isso filtrando primeiro pela
tolerancia de staleness configurada, e so entao escolhendo, entre as
replicas que passam no filtro, a mais atualizada — minimizando a chance
de servir dados obsoletos mesmo dentro do que e tecnicamente aceitavel.

## Arquitetura

- `src/staleness_balancer/balancer.py` —
  `ReplicaStalenessReadBalancer`: mantem um dicionario simples de
  `replica_id -> lag_seconds`; `pick_replica()` usa `min()` com o lag
  como chave sobre o resultado de `eligible_replicas()`, que filtra por
  `lag <= max_staleness_seconds`.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from staleness_balancer.balancer import ReplicaStalenessReadBalancer

balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=2.0)

# atualizado periodicamente por um processo de monitoramento de replicacao
balancer.update_replica_lag("replica-us-east-1", lag_seconds=0.3)
balancer.update_replica_lag("replica-us-east-2", lag_seconds=5.0)

replica_escolhida = balancer.pick_replica()
if replica_escolhida is None:
    executar_leitura_no_primario()
else:
    executar_leitura_na_replica(replica_escolhida)
```

## Testes

```powershell
pytest -v
```

12 testes cobrindo elegibilidade dentro e exatamente no limite da
tolerancia, exclusao por lag excessivo, escolha da menos atrasada entre
elegiveis, ausencia de replica elegivel (e sem nenhuma replica
registrada), mudanca de elegibilidade apos atualizacao de lag, remocao
de replica, consulta de lag (incluindo replica desconhecida) e
validacao dos parametros.

## Limitacoes conhecidas

- Assume que o lag e informado por um processo externo de monitoramento
  de replicacao; nao mede o lag diretamente.
- Nao implementa nenhuma forma de balanceamento de carga entre as
  replicas elegiveis alem de sempre escolher a menos atrasada — um
  sistema de producao poderia querer balancear carga entre varias
  replicas igualmente frescas, nao so escolher sempre a mesma.

## Licenca

MIT
