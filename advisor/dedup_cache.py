"""Dedup: scene_cluster -> plan. Scene trùng + plan hash giống -> hiển thị lại, không gen."""
import hashlib
import json
import time

from advisor import config


def plan_hash(plan):
    return hashlib.md5(json.dumps({k: plan[k] for k in sorted(plan) if not k.startswith("_")},
                                  sort_keys=True).encode()).hexdigest()


class DedupCache:
    def __init__(self, ttl=config.DEDUP_TTL_S):
        self.ttl = ttl
        self._cache = {}  # cluster -> (plan, plan_hash, ts)

    def get(self, cluster, plan):
        """Trả plan cũ nếu cluster+hash giống và chưa hết TTL, không thì None."""
        if cluster in self._cache:
            old, h, ts = self._cache[cluster]
            if h == plan_hash(plan) and time.time() - ts < self.ttl:
                return old
        self._cache[cluster] = (plan, plan_hash(plan), time.time())
        return None
