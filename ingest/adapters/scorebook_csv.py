"""Compatibility import; implementation lives in varsityapex.adapters.scorebook_csv."""
import sys as _sys
import varsityapex.adapters.scorebook_csv as _implementation
_sys.modules[__name__] = _implementation
