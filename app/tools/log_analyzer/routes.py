"""Interfaz web del analizador; los registros no se guardan en disco."""
from flask import current_app, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

from . import log_analyzer_bp
from .analyzer import analyze

MAX_BYTES = 5 * 1024 * 1024


@log_analyzer_bp.route('/', methods=['GET', 'POST'])
def index():
    result = None
    error = None
    filters = {'severity': 'all', 'service': '', 'term': ''}
    if request.method == 'POST':
        filters = {k: request.form.get(k, '') for k in filters}
        if not filters['severity']:
            filters['severity'] = 'all'
        if request.content_length is not None and request.content_length > MAX_BYTES + 32 * 1024:
            error = 'La petición supera el límite permitido (5 MiB de logs).'
        else:
            file = request.files.get('logfile')
            if file and file.filename:
                raw = file.stream.read(MAX_BYTES + 1)
            else:
                raw = request.form.get('logtext', '').encode('utf-8')
            if len(raw) > MAX_BYTES:
                error = 'El contenido supera el límite de 5 MiB.'
            elif not raw.strip():
                error = 'Pega registros o selecciona un archivo de texto.'
            elif b'\x00' in raw:
                error = 'Solo se admiten registros de texto, no archivos binarios.'
            else:
                try:
                    result = analyze(raw.decode('utf-8-sig', errors='replace'), **filters)
                except ValueError as exc:
                    error = str(exc)
    return render_template('tools/log_analyzer/index.html', result=result, error=error, filters=filters)
