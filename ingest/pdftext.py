"""Compatibility import; implementation lives in varsityapex.pdftext."""
import sys as _sys
import varsityapex.pdftext as _implementation
_sys.modules[__name__] = _implementation
