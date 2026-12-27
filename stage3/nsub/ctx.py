"""Explicit computation context: semantics, clock, configuration, statistics and caches. Nothing in nsub keeps
module-level mutable state; every function receives the context it may read or change.
Cache lifetimes: bank cache = one task (cleared by end_task); Fn memos = the life of the knowledge object."""
import time
from .sem import NatAR58


class Config:
    def __init__(self, cpu=20.0, dmax=2, window=30, obs_key=False, share_bank=False, skip_bound=False, mem_cap_gib=3, bnb=False, evform=False):
        self.evform = evform                           # formation by improvement events (separation contract); off = AR58 rule
        self.cpu, self.dmax, self.window, self.mem_cap_gib, self.bnb = cpu, dmax, window, mem_cap_gib, bnb
        self.obs_key, self.share_bank, self.skip_bound = obs_key, share_bank, skip_bound


class Context:
    def __init__(self, cfg, mode="cpu", k=None):
        self.cfg, self.mode, self.k = cfg, mode, k
        self.apps = [0]
        self.sem = NatAR58(self.apps if mode == "wu" else None)
        self.stats = {"bottom": {"domain": 0, "resource": 0, "error": 0}, "per_tag": {}, "bank_hits": 0, "bank_resumes": 0}
        self.banks = {}
        self.owner = None                              # knowledge item whose offer opened the running search (cost ledger only)
        self.trace = None                              # list collecting enumeration-call fingerprints of the current task

    def now(self):
        return self.apps[0] * self.k if self.mode == "wu" else time.process_time()

    def end_task(self):
        self.banks.clear()
