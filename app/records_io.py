"""Compatibility import; implementation lives in varsityapex.records_io."""
import sys as _sys
import varsityapex.records_io as _implementation
_sys.modules[__name__] = _implementation
