"""VarsityApex sports results SDK."""
__version__ = "0.1.0"
# Keep imports lazy while legacy application compatibility modules load.
from .shapes import Meet, Dual, Game, Shape, Mark, MarkType, Provenance, ReviewState, Entry, Event, Competitor, Line, Period, BoxScore, TeamScore, Tournament, Entrant, Round, Matchup, parse_mark, score_meet, build_bracket, advance
from .brackets import layout as layout_bracket
from .records_io import contest_to_dict, load_contest_dict
from .sdk import ingest, validate, supported_formats, ImportResult, Check, UnsupportedFormat
from .resolve import Resolver
