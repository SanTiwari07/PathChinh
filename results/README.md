# Results files

| Path | Contents |
|---|---|
| `PREREGISTRATION.md` | Settings and predictions, written before the runs |
| `<road>/60cm/` | Main result: `zones.csv`, `observations.csv`, `excluded.csv`, `audit.json`, `review.json` |
| `<road>/45cm`, `<road>/75cm` | Same with another minimum shift |
| `<road>/60cm_slow` | The experimental slow-shift detector, not used in the product |
| `<road>/planted.csv` | Counts from hazards planted in the real tracks |

To repeat a run, download the recording from [Zenodo](../docs/SOURCES.md#data) and use the rectangle in `PREREGISTRATION.md`:

```bash
pathchinh analyse DEL_4.csv --bounds 0 200 0 10.5 --out check
pathchinh plant DEL_4.csv --bounds 0 200 0 10.5 --out planted.csv
```

To try the blind test yourself, let the program hide a one-metre dodge for 15% of riders in one zone. The answer goes only to `answer.txt`, so look at the page first:

```bash
pathchinh analyse DEL_4.csv --bounds 0 200 0 10.5 --hide 1 --out hidden
pathchinh build --run hidden/review.json --out hidden.html
```

What they mean: [docs/RESULTS.md](../docs/RESULTS.md).
