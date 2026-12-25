import pytest

from staleness_balancer.balancer import ReplicaStalenessReadBalancer


def test_replica_within_tolerance_is_eligible():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    balancer.update_replica_lag("replica-1", lag_seconds=2)
    assert balancer.eligible_replicas() == ["replica-1"]


def test_replica_beyond_tolerance_is_not_eligible():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    balancer.update_replica_lag("replica-1", lag_seconds=10)
    assert balancer.eligible_replicas() == []


def test_replica_exactly_at_tolerance_is_eligible():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    balancer.update_replica_lag("replica-1", lag_seconds=5)
    assert balancer.eligible_replicas() == ["replica-1"]


def test_pick_replica_chooses_least_lagged_among_eligible():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=10)
    balancer.update_replica_lag("replica-1", lag_seconds=8)
    balancer.update_replica_lag("replica-2", lag_seconds=2)
    balancer.update_replica_lag("replica-3", lag_seconds=5)

    assert balancer.pick_replica() == "replica-2"


def test_pick_replica_returns_none_when_no_replica_is_eligible():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    balancer.update_replica_lag("replica-1", lag_seconds=20)
    assert balancer.pick_replica() is None


def test_pick_replica_returns_none_with_no_replicas_at_all():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    assert balancer.pick_replica() is None


def test_updating_lag_changes_eligibility():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    balancer.update_replica_lag("replica-1", lag_seconds=3)
    assert balancer.pick_replica() == "replica-1"

    balancer.update_replica_lag("replica-1", lag_seconds=50)  # replica ficou muito atrasada
    assert balancer.pick_replica() is None


def test_remove_replica_excludes_it_from_consideration():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    balancer.update_replica_lag("replica-1", lag_seconds=2)
    balancer.remove_replica("replica-1")
    assert balancer.pick_replica() is None


def test_replica_lag_returns_current_lag_value():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    balancer.update_replica_lag("replica-1", lag_seconds=3)
    assert balancer.replica_lag("replica-1") == 3


def test_replica_lag_returns_none_for_unknown_replica():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    assert balancer.replica_lag("fantasma") is None


def test_negative_max_staleness_raises():
    with pytest.raises(ValueError):
        ReplicaStalenessReadBalancer(max_staleness_seconds=-1)


def test_negative_lag_raises():
    balancer = ReplicaStalenessReadBalancer(max_staleness_seconds=5)
    with pytest.raises(ValueError):
        balancer.update_replica_lag("replica-1", lag_seconds=-1)
