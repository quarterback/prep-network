import argparse
import json
import sys
from pathlib import Path
from .sdk import ingest, supported_formats

def main(argv=None):
    p=argparse.ArgumentParser(prog="varsityapex")
    sub=p.add_subparsers(dest="command", required=True)
    sub.add_parser("formats")
    imp=sub.add_parser("import")
    imp.add_argument("source")
    imp.add_argument("--adapter", choices=sorted(supported_formats()))
    imp.add_argument("--schools")
    imp.add_argument("--sport")
    imp.add_argument("--season")
    imp.add_argument("--placing-table", choices=["track_16","track_dual","swim_16"])
    imp.add_argument("--out")
    imp.add_argument("--fail-on-findings", action="store_true")
    args=p.parse_args(argv)
    if args.command=="formats":
        print(json.dumps(supported_formats(),indent=2))
        return 0
    try:
        schools=None
        if args.schools:
            doc=json.loads(Path(args.schools).read_text(encoding="utf-8"))
            schools=doc["schools"] if isinstance(doc,dict) else doc
            if not isinstance(schools,list):
                raise ValueError("School directory must be an array")
        result=ingest(args.source,adapter=args.adapter,schools=schools,sport=args.sport,
                      season=args.season,placing_table=args.placing_table)
        output=result.to_json(args.out)
        if args.out is None:
            sys.stdout.write(output)
        return int(args.fail_on_findings and any(c.status=="fail" for group in result.checks for c in group))
    except (OSError,ValueError,TypeError,KeyError,IndexError) as exc:
        print("varsityapex: "+str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
