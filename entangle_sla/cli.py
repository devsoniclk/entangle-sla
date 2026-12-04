from __future__ import annotations
import argparse, json, sys
from . import __version__
from .core import evaluate, load_log, validate_sla


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="entangle-sla", description="Check a quantum network against an entanglement SLA.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="check an SLA file"); v.add_argument("sla")
    c = sub.add_parser("check", help="evaluate a measurement log against an SLA")
    c.add_argument("sla"); c.add_argument("log", help="CSV: window_start,pairs,zz_same,zz_diff,xx_same,xx_diff,yy_same,yy_diff")
    c.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    sla = json.load(open(a.sla))
    errs = validate_sla(sla)
    if errs or a.cmd == "validate":
        for e in errs:
            print(f"problem: {e}")
        print("SLA valid" if not errs else f"{len(errs)} problem(s)")
        return 1 if errs else 0
    r = evaluate(sla, load_log(a.log))
    if a.format == "json":
        print(json.dumps(r, indent=2))
    else:
        print(f"{r['sla']}: {r['windows_met']}/{r['windows']} windows met, availability {r['availability']:.1%} (required {r['required']:.1%})")
        for w in r["detail"]:
            if not w["ok"]:
                why = []
                if not w["rate_ok"]: why.append(f"rate {w['pairs_per_s']:.1f}/s")
                if not w["fidelity_ok"]: why.append(f"fidelity {w['fidelity']} (lower bound {w['fidelity_lower']})")
                print(f"  BREACH {w['window']}: " + ", ".join(why))
        print(("COMPLIANT" if r["compliant"] else "NOT COMPLIANT") + (f", service credit {r['credit_pct']:.1f}%" if r["credit_pct"] else ""))
    return 0 if r["compliant"] else 1


if __name__ == "__main__":
    sys.exit(main())
