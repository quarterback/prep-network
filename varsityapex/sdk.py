"""Import source documents without publishing or silently resolving uncertainty."""
from __future__ import annotations
from dataclasses import asdict, dataclass, replace
from pathlib import Path
import hashlib
import json
import re

from . import pdftext, records_io
from .adapters import hytek_pdf, hytek_swim, scorebook_csv, dual_card
from .resolve import Resolver, Resolution, apply_to_contest
from .shapes import Meet, Dual, Game, Contest, ReviewState, SourceType, score_meet

class UnsupportedFormat(ValueError):
    pass

def supported_formats():
    return {
        "hytek_pdf": "Hy-Tek track & field text-layer PDF",
        "hytek_swim": "Hy-Tek swimming text results",
        "scorebook_csv": "Tagged GAME/TEAM/PLAYER scorebook CSV",
        "dual_card": "Fixed-width dual match card",
    }

@dataclass(frozen=True)
class Check:
    code: str
    status: str
    detail: str

@dataclass
class ImportResult:
    adapter: str
    source_sha256: str
    contests: list[Contest]
    checks: list[list[Check]]
    resolutions: list[list[Resolution]]

    def to_dict(self):
        return {"format": "varsityapex.import/0.1", "adapter": self.adapter,
                "sourceSha256": self.source_sha256, "reviewState": "needs_review",
                "records": [{"contest": records_io.contest_to_dict(c, sequence=i),
                             "checks": [asdict(x) for x in self.checks[i]],
                             "resolutions": [asdict(x) for x in self.resolutions[i]]}
                            for i,c in enumerate(self.contests)]}

    def to_json(self, path=None):
        result = json.dumps(self.to_dict(), ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if path is not None:
            Path(path).write_text(result, encoding="utf-8")
        return result

def _check(code, value, detail):
    return Check(code, "not_checked" if value is None else "pass" if value else "fail", detail)

def validate(contest, *, placing_table=None):
    """Report only checks implemented by the inherited model."""
    out = [_check("name", bool(contest.name.strip()), "Contest name present"),
           _check("source", bool(contest.provenance and contest.provenance.source_sha256),
                  "Source hash present; not an attestation of accuracy")]
    p = contest.provenance
    if p and p.notes and ("disagree" in p.notes.lower() or p.confidence < 0.9):
        out.append(_check("adapter_warning", False, p.notes))
    if isinstance(contest, Game):
        out.append(_check("teams", bool(contest.home and contest.away and contest.home != contest.away), "Distinct teams"))
        if contest.status == "final":
            out.append(_check("final_score", contest.home_score is not None and contest.away_score is not None, "Final scores present"))
        out.append(_check("period_totals", contest.periods_agree() if contest.periods else None, "Supported period aggregation"))
        if contest.box and not contest.box.sections:
            for col in contest.box.columns:
                out.append(_check("box_total:" + col, contest.box.totals_agree(col), "Printed total versus player rows; not all columns are additive"))
        else:
            out.append(_check("box_totals", None, "No single-section box score to check"))
    elif isinstance(contest, Dual):
        out.append(_check("teams", bool(contest.home and contest.away and contest.home != contest.away), "Distinct teams"))
        out.append(_check("lines", bool(contest.lines), "Match lines present"))
        actual = contest.compute_points()
        printed = (contest.home_points, contest.away_points)
        out.append(_check("dual_totals", None if None in printed else actual == printed, f"Computed {actual} versus printed {printed}"))
    elif isinstance(contest, Meet):
        out.append(_check("entries", bool(contest.events and any(e.entries for e in contest.events)), "Results present"))
        if placing_table is None or not contest.team_scores:
            out.append(_check("meet_totals", None, "Requires printed totals and explicit placing table"))
        else:
            if placing_table not in ("track_16", "track_dual", "swim_16"):
                raise ValueError("Unsupported simple placing table")
            def totals(rows):
                return {(r.school,r.gender,r.division):r.points for r in rows}
            out.append(_check("meet_totals", totals(score_meet(contest, placing_table)) == totals(contest.team_scores),
                              "Simple placing-table comparison; specialized rules require review"))
    else:
        raise TypeError("Expected Meet, Dual, or Game")
    return out

def _detect(raw):
    if raw.startswith(b"%PDF-"):
        return "hytek_pdf"
    head = raw[:4000].decode("utf-8", errors="replace")
    if "HY-TEK" in head.upper():
        return "hytek_swim"
    if re.search(r"^GAME,", head, re.M) or "LINESCORE" in head:
        return "scorebook_csv"
    if "DUAL MATCH CARD" in head.upper() or re.search(r"^S1\s", head, re.M):
        return "dual_card"
    raise UnsupportedFormat("Unrecognized source format; specify an adapter")

def ingest(path, *, adapter=None, source_uri=None, sport=None, season=None,
           schools=None, aliases=None, placing_table=None):
    path = Path(path)
    raw = path.read_bytes()
    if not raw:
        raise UnsupportedFormat("Empty input")
    chosen = adapter or _detect(raw)
    if chosen not in supported_formats():
        raise UnsupportedFormat("Unsupported adapter: " + chosen)
    uri = str(path) if source_uri is None else source_uri
    digest = hashlib.sha256(raw).hexdigest()
    if chosen == "hytek_pdf":
        if not raw.startswith(b"%PDF-"):
            raise UnsupportedFormat("PDF required")
        contests = hytek_pdf.parse_pages(pdftext.pages(raw), source_uri=uri)
    else:
        if raw.startswith(b"%PDF-"):
            raise UnsupportedFormat("Text adapter cannot read a PDF")
        text = raw.decode("utf-8-sig", errors="strict")
        if chosen == "hytek_swim":
            contests = hytek_swim.parse_text(text, source_uri=uri)
        elif chosen == "scorebook_csv":
            contests = scorebook_csv.parse_text(text, source_uri=uri, sha256=digest)
        else:
            contests = dual_card.parse_text(text, source_uri=uri, sha256=digest)
    if not contests or not any(
        (isinstance(c, Meet) and c.events and any(e.entries for e in c.events))
        or (isinstance(c, Dual) and c.lines)
        or (isinstance(c, Game) and c.home and c.away) for c in contests):
        raise UnsupportedFormat("No supported results found")
    if aliases is not None and schools is None:
        raise ValueError("Aliases require a school directory")
    if schools is not None and any(not isinstance(s, dict) or not isinstance(s.get("name"), str) or not s["name"].strip() for s in schools):
        raise ValueError("School directory must contain nonempty name objects")
    if aliases and any(v not in {s["name"] for s in schools} for v in aliases.values()):
        raise ValueError("Alias targets must exist in the school directory")
    checks, resolutions = [], []
    for c in contests:
        p = c.provenance
        if p is None:
            raise ValueError("Adapter returned record without provenance")
        c.sport = c.sport or sport
        c.season = c.season or season
        c.provenance = replace(p, source_sha256=digest,
            source_type=SourceType.HYTEK_PDF if chosen in ("hytek_pdf","hytek_swim") else p.source_type,
            adapter_version=p.adapter_version if p.adapter_version != "0" else "0.1.0",
            review_state=ReviewState.REJECTED if p.review_state == ReviewState.REJECTED else ReviewState.NEEDS_REVIEW)
        if schools is not None:
            resolver = Resolver(schools, aliases)
            apply_to_contest(c, resolver)
            report = list(resolver.report.resolutions.values())
            unresolved = [r for r in report if not r.ok]
            fuzzy = [r for r in report if r.method == "fuzzy"]
            identity = _check("school_resolution", not unresolved and not fuzzy,
                              f"{len(unresolved)} unresolved, {len(fuzzy)} fuzzy; inspect resolutions")
        else:
            report = []
            identity = _check("school_resolution", None, "No school directory supplied; original names retained")
        resolutions.append(report)
        checks.append(validate(c, placing_table=placing_table) + [identity])
    return ImportResult(chosen, digest, list(contests), checks, resolutions)
