# entangle-sla

**Service level agreements for quantum networks, checked from the data.**

Quantum networks are starting to sell entanglement as a service, and there is no standard way to write or verify what was promised. `entangle-sla` defines a small SLA format (pairs per second, fidelity, availability, service credits) and checks it against the provider's measurement log.

```bash
pip install git+https://github.com/devsoniclk/entangle-sla
entangle-sla validate examples/sla.json
entangle-sla check examples/sla.json examples/log.csv
```

```
Example metro link A-B: 3/5 windows met, availability 60.0% (required 90.0%)
  BREACH 2026-12-01T00:02Z: rate 83.3/s
  BREACH 2026-12-01T00:03Z: fidelity 0.7774 (lower bound 0.7384)
NOT COMPLIANT, service credit 5.0%
```

Fidelity to the Bell state is estimated from Z, X and Y correlation counts, F = (1 + XX - YY + ZZ) / 4, and judged on a Hoeffding lower confidence bound, so a window cannot pass on a lucky small sample. The log is one CSV row per window: `window_start,pairs,zz_same,zz_diff,xx_same,xx_diff,yy_same,yy_diff`. Example data is fictional. MIT licensed, no dependencies.

## Tests

```bash
python3 -m unittest discover -s tests
```
