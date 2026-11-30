from flask import Blueprint

log_analyzer_bp = Blueprint('log_analyzer', __name__, url_prefix='/tools/log-analyzer')

from . import routes  # noqa: E402,F401
