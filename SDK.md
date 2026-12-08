# VarsityApex SDK

Recover structured sports results from published source documents. Python 3.10+; no runtime dependencies. Local processing; no network calls.

## Install from a checkout

```sh
python -m pip install .
```

After merge, install directly from GitHub with `python -m pip install 'git+https://github.com/quarterback/prep-network.git'`. A PyPI release is not yet available.

## Import

```python
from varsityapex import ingest
result = ingest("championships.pdf", adapter="hytek_pdf")
result.to_json("results.json")
for contest, checks in zip(result.contests, result.checks):
    print(contest.name, [(c.code, c.status) for c in checks])
```

```sh
varsityapex formats
varsityapex import championships.pdf --adapter hytek_pdf --out results.json
varsityapex import scorebook.csv --schools schools.json --fail-on-findings
```

Supported adapters: Hy-Tek track and field embedded-text PDF; Hy-Tek swimming text; tagged GAME/TEAM/PLAYER CSV; fixed-width dual match cards. These are format-specific parsers, not arbitrary document extraction or OCR. The wheel excludes source specimens and fictional association data.

The existing model represents meets, duals, games and tournaments. Import returns a versioned `varsityapex.import/0.1` envelope with canonical records, source hash, adapter version, checks and identity resolution reports. All imports remain candidates for review; pass, fail and not_checked are distinct. Unknown names remain in the record, fuzzy matches are flagged, and aliases must refer to known schools. Pass school directory as a list of name objects or CLI JSON file. A source hash is not evidence that the source is true.

`parse_mark`, `score_meet`, `build_bracket`, `advance`, `layout_bracket`, `contest_to_dict` and `load_contest_dict` expose existing primitives. The simple placing tables do not implement all federation rules, cross-country team selection, ties or relay policies. Multi-section box-score totals are not fully validated. The JSON record format is inherited and provisional, not an IPTC export.

`--fail-on-findings` exits 1 for performed check failures; unsupported input exits 2. Exit 0 is not publication approval.

## Verification

Run `python -m pytest -q` in the source repository. The reference application imports the same canonical modules through compatibility imports. SDK CI also installs the wheel outside the checkout.

This is an initial SDK release candidate, not a hosted API. Licensing for standalone distribution must be confirmed by the repository owner.
