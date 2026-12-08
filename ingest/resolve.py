"""Compatibility import; implementation lives in varsityapex.resolve."""
import sys as _sys
import varsityapex.resolve as _implementation
_sys.modules[__name__] = _implementation
