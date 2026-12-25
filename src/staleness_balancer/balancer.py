from typing import Dict, List, Optional


class ReplicaStalenessReadBalancer:
    """Roteia consultas de LEITURA para replicas de banco de dados,
    excluindo qualquer replica cujo atraso de replicacao (lag) exceda a
    tolerancia de staleness configurada -- o problema classico de
    escalar leituras com replicas assincronas: ler de uma replica
    atrasada demais pode retornar dados obsoletos de uma forma
    inaceitavel para o caso de uso (ex: um usuario que acabou de
    atualizar seu perfil e imediatamente le o perfil antigo de uma
    replica que ainda nao recebeu a atualizacao).

    Entre as replicas DENTRO da tolerancia, escolhe a com o MENOR lag
    (a mais atualizada), minimizando a chance de servir dados obsoletos
    mesmo dentro do que e tecnicamente aceitavel. Se NENHUMA replica
    estiver dentro da tolerancia, retorna `None`, sinalizando ao
    chamador que a leitura deve cair de volta para o primario (que
    nunca tem lag, por definicao).
    """

    def __init__(self, max_staleness_seconds: float):
        if max_staleness_seconds < 0:
            raise ValueError("max_staleness_seconds nao pode ser negativo")
        self._max_staleness_seconds = max_staleness_seconds
        self._replica_lag: Dict[str, float] = {}

    def update_replica_lag(self, replica_id: str, lag_seconds: float) -> None:
        if lag_seconds < 0:
            raise ValueError("lag_seconds nao pode ser negativo")
        self._replica_lag[replica_id] = lag_seconds

    def remove_replica(self, replica_id: str) -> None:
        self._replica_lag.pop(replica_id, None)

    def eligible_replicas(self) -> List[str]:
        return [
            replica_id
            for replica_id, lag in self._replica_lag.items()
            if lag <= self._max_staleness_seconds
        ]

    def pick_replica(self) -> Optional[str]:
        eligible = self.eligible_replicas()
        if not eligible:
            return None
        return min(eligible, key=lambda replica_id: self._replica_lag[replica_id])

    def replica_lag(self, replica_id: str) -> Optional[float]:
        return self._replica_lag.get(replica_id)
