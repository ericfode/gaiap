"""Which entries a row names when the list is short: those that moved most in it, else the earliest"""


class Listed(list):
    def __init__(self, ids, sizes):
        super().__init__(ids)
        self.sizes = sizes

    def largest(self, limit):
        ranked = sorted(range(len(self)), key=lambda i: (-abs(self.sizes[self[i]]), i))
        return [self[i] for i in sorted(ranked[:limit])]


def shortened(x, limit, key=None):
    if isinstance(x, dict):
        return {k: shortened(v, limit, k) for k, v in x.items()}
    if not isinstance(x, list):
        return x
    if isinstance(x, Listed):
        return x.largest(limit)
    return x[:limit] if key in ("entries", "names") else [shortened(v, limit) for v in x]
