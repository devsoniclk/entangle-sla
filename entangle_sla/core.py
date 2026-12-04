"""SLA format and verification from measurement logs.

An SLA promises, per measurement window: a minimum rate of delivered pairs, a
minimum fidelity to the Bell state |Phi+>, and an availability share of windows
meeting both. Fidelity is estimated from correlation counts in the Z, X and Y
bases, F = (1 + <XX> - <YY> + <ZZ>) / 4, and judged on a one-sided Hoeffding
lower confidence bound, so a provider cannot pass on a lucky small sample."""
from __future__ import annotations
import csv, math
from typing import Dict, List

BASES = ("zz", "xx", "yy")
SLA_FIELDS = {"name", "provider", "customer", "window_s", "min_pairs_per_s", "min_fidelity", "confidence", "availability", "credit_per_breach_pct"}


def validate_sla(s: Dict) -> List[str]:
    errs = [f"missing {k}" for k in ("name", "window_s", "min_pairs_per_s", "min_fidelity", "availability") if k not in s]
    if set(s) - SLA_FIELDS:
        errs.append(f"unknown fields {sorted(set(s) - SLA_FIELDS)}")
    if not errs:
        if not 0.25 <= s["min_fidelity"] <= 1: errs.append("min_fidelity must be in [0.25, 1]")
        if not 0 < s["availability"] <= 1: errs.append("availability must be in (0, 1]")
        if not 0 < s.get("confidence", 0.95) < 1: errs.append("confidence must be in (0, 1)")
        if s["window_s"] <= 0 or s["min_pairs_per_s"] < 0: errs.append("window_s > 0 and min_pairs_per_s >= 0")
    return errs


def correlator(same: int, diff: int) -> float:
    n = same + diff
    return (same - diff) / n if n else 0.0


def fidelity(row: Dict) -> Dict:
    """Point estimate and lower bound. Each correlator is a mean of +/-1 outcomes;
    Hoeffding per basis with the error budget split across the three bases."""
    e = {b: correlator(int(row[f"{b}_same"]), int(row[f"{b}_diff"])) for b in BASES}
    f = (1 + e["xx"] - e["yy"] + e["zz"]) / 4
    return {"f": f, "e": e, "n": {b: int(row[f"{b}_same"]) + int(row[f"{b}_diff"]) for b in BASES}}


def lower_bound(fd: Dict, confidence: float) -> float:
    delta = (1 - confidence) / 3
    slack = 0.0
    for b in BASES:
        n = fd["n"][b]
        if n == 0:
            return 0.0
        slack += math.sqrt(2 * math.log(1 / delta) / n) / 4   # range 2, weight 1/4
    return max(0.0, fd["f"] - slack)


def load_log(path: str) -> List[Dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def evaluate(sla: Dict, rows: List[Dict]) -> Dict:
    conf = sla.get("confidence", 0.95)
    out = []
    for r in rows:
        rate = int(r["pairs"]) / sla["window_s"]
        fd = fidelity(r)
        lb = lower_bound(fd, conf)
        rate_ok, fid_ok = rate >= sla["min_pairs_per_s"], lb >= sla["min_fidelity"]
        out.append({"window": r["window_start"], "pairs_per_s": rate, "fidelity": round(fd["f"], 4),
                    "fidelity_lower": round(lb, 4), "rate_ok": rate_ok, "fidelity_ok": fid_ok, "ok": rate_ok and fid_ok})
    met = sum(w["ok"] for w in out)
    avail = met / len(out) if out else 0.0
    breaches = len(out) - met
    return {"sla": sla["name"], "windows": len(out), "windows_met": met, "availability": avail,
            "required": sla["availability"], "compliant": avail >= sla["availability"],
            "credit_pct": min(100.0, breaches * sla.get("credit_per_breach_pct", 0.0)), "detail": out}
