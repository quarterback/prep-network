"""Compatibility import; implementation lives in varsityapex.shapes."""
import sys as _sys
import varsityapex.shapes as _implementation
_sys.modules[__name__] = _implementation
