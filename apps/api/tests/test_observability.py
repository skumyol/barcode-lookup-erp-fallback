import logging
from unittest.mock import patch

import pytest

from app.observability.cost import CostTracker
from app.observability.logging import setup_logging
from app.observability.metrics import track_latency


def test_cost_tracker_initial_total_is_zero():
    ct = CostTracker()
    assert ct.total == 0.0


def test_cost_tracker_add_increments_total():
    ct = CostTracker()
    ct.add(1.5)
    assert ct.total == 1.5
    ct.add(2.5)
    assert ct.total == 4.0


def test_track_latency_context_manager_runs_without_error():
    with track_latency("test_op"):
        pass


def test_setup_logging_sets_basic_config():
    with patch("logging.basicConfig") as mock_basic:
        setup_logging()
        mock_basic.assert_called_once_with(
            level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
        )
