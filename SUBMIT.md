# P4: Pincode Serviceability API

## How to run
Run the following command from the repository root:
```bash
pip install -r requirements.txt && python app.py
```

Open this exact URL in a browser to test:
`http://127.0.0.1:5000/serviceability?pincode=560020&cod_amount=1200`

## Assumptions I made
- **Duplicate pincodes (`411001`):** `p4_pincodes.csv` contains two conflicting rows for `411001` (`cod_allowed=Y, max_cod=10000` followed by `cod_allowed=N, max_cod=0`). I assumed the CSV is append-ordered, so the latest row overrides earlier entries (which is also the safer/more conservative choice).
- **Non-serviceable pincodes with `cod_allowed=Y` (`560023`, `560999`):** If `serviceable` is `N`, delivery is not possible, so `cod_allowed` is forced to `false` regardless of the CSV flag.
- **Missing `max_cod` (`411045`):** When `cod_allowed=Y` but `max_cod` is blank, I conservatively disallow COD (`cod_allowed: false`) with a clear reason rather than allowing unlimited COD risk.
- **Unknown pincodes:** Any valid 6-digit pincode not present in the CSV returns HTTP `200` with `serviceable: false` and `cod_allowed: false`.
- **Optional `cod_amount`:** If `cod_amount` is omitted, it defaults to `0`. Negative or non-numeric values return HTTP `400`.

## One thing the AI got wrong and how I caught it
The initial generated code converted `max_cod` directly with `float(row["max_cod"])` without checking for empty strings. When I inspected `p4_pincodes.csv`, I spotted that pincode `411045` has a blank `max_cod` value, which would have crashed the server on startup with a `ValueError`. I updated the loader to safely parse blank values as `None` and handle them explicitly in the endpoint.

## One bug I hit and how I fixed it
For pincodes like `560023` and `560999` where the CSV has `serviceable=N` and `cod_allowed=Y`, an early version checked `serviceable` and `cod_allowed` independently and returned `serviceable: false, cod_allowed: true`. I fixed this by short-circuiting immediately when `serviceable` is `False` so `cod_allowed` is always `False` for unserviceable pincodes.

## What I would do with more time
- Add automated unit tests (`pytest`) covering all CSV edge cases (`411001`, `411045`, `560023`, unknown pincodes, and invalid inputs).
- Support hot-reloading or moving pincode data into SQLite/PostgreSQL with an admin endpoint to update serviceability rules without restarting the server.
- Add structured logging and a `/health` endpoint for deployment monitoring.
