"""AR15 fix candidate: an unknown semantics ends as UNSUPPORTED(domain) with domain_guard, not with KeyError."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
import pytest
import l3w_worker as W


def test_unknown_domain_unsupported():
    W.OPTS.clear(); W.OPTS.update({"domain_guard": True})
    res, lib, inv = W.session("rat", [{"id": "t1", "fit": [[[1, 2], [1, 2]]]}], [], None)
    W.OPTS.clear()
    assert res["t1"]["status"] == "UNSUPPORTED(domain)" and lib == []


def test_without_guard_keyerror():
    W.OPTS.clear()
    with pytest.raises(KeyError):
        W.session("rat", [{"id": "t1", "fit": [[[1, 2], [1, 2]]]}], [], None)
