"""
API 라우트 모듈
"""

from flask import Blueprint

graph_bp = Blueprint('graph', __name__)
simulation_bp = Blueprint('simulation', __name__)
report_bp = Blueprint('report', __name__)
paper_trading_bp = Blueprint('paper_trading', __name__)

_paper_routes_loaded = False
_legacy_routes_loaded = False


def load_routes(include_legacy: bool = True) -> None:
    """Attach route functions while allowing lightweight app/test startup."""
    global _paper_routes_loaded, _legacy_routes_loaded
    if not _paper_routes_loaded:
        from . import paper_trading  # noqa: F401
        _paper_routes_loaded = True
    if include_legacy and not _legacy_routes_loaded:
        from . import graph, simulation, report  # noqa: F401
        _legacy_routes_loaded = True
