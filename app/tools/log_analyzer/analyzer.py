"""Análisis local, sin almacenamiento, de logs Linux en texto plano."""
from collections import Counter
from datetime import datetime
import ipaddress
import re

MAX_LINES = 50000
MAX_EVENTS = 300

SYSLOG = re.compile(r'^(?P<date>[A-Z][a-z]{2}\s+\d{1,2}\s+\d\d:\d\d:\d\d)\s+(?P<host>\S+)\s+(?P<service>[\w./@-]+)(?:\[(?P<pid>\d+)\])?:\s*(?P<msg>.*)$')
ISO = re.compile(r'^(?P<date>\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[.,]\d+)?(?:Z|[+-]\d\d:?\d\d)?)\s+(?P<host>\S+)\s+(?P<service>[\w./@-]+)(?:\[(?P<pid>\d+)\])?:\s*(?P<msg>.*)$')
NGINX = re.compile(r'^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<date>[^]]+)\]\s+"(?P<request>[^"]*)"\s+(?P<status>\d{3})\s+(?P<bytes>\S+)(?:\s+.*)?$')
IP_RE = re.compile(r'(?<![\w:.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])')
USER_RE = re.compile(r'\b(?:for (?:invalid user )?|user[= ])([\w.@-]+)', re.IGNORECASE)
REDACT = re.compile(r'(?i)\b(password|passwd|token|secret|authorization|apikey|api_key)\s*[:=]\s*(\S+)')

RULES = (
    ('ssh_failed', 'SSH: autenticación fallida', 'warning', re.compile(r'Failed password|authentication failure|Invalid user', re.I)),
    ('ssh_success', 'SSH: acceso correcto', 'info', re.compile(r'Accepted (?:password|publickey)', re.I)),
    ('sudo', 'sudo: ejecución privilegiada', 'info', re.compile(r'\bsudo\b.*(?:COMMAND=|session opened)', re.I)),
    ('oom', 'Memoria: proceso terminado por OOM', 'critical', re.compile(r'out of memory|oom-killer|killed process .*total-vm', re.I)),
    ('disk', 'Almacenamiento: posible error', 'critical', re.compile(r'no space left on device|I/O error|read-only file system|filesystem.*error', re.I)),
    ('service_fail', 'Servicio: fallo', 'warning', re.compile(r'failed to start|entered failed state|main process exited|start request repeated too quickly', re.I)),
    ('kernel', 'Kernel: incidencia', 'warning', re.compile(r'kernel panic|segfault|general protection fault', re.I)),
    ('firewall', 'Firewall: tráfico rechazado', 'info', re.compile(r'\b(?:UFW BLOCK|DROP|REJECT)\b', re.I)),
)


def _ip(text):
    for match in IP_RE.finditer(text):
        try:
            return str(ipaddress.ip_address(match.group(0)))
        except ValueError:
            continue
    return None


def _severity(message, service, status=None):
    if status is not None:
        if status >= 500:
            return 'critical'
        if status >= 400:
            return 'warning'
        return 'info'
    for _, _, level, pattern in RULES:
        if pattern.search(message):
            return level
    if re.search(r'\b(?:fatal|critical|emergency|panic)\b', message, re.I):
        return 'critical'
    if re.search(r'\b(?:error|failed|denied|warning|warn)\b', message, re.I):
        return 'warning'
    return 'info'


def _event(line, n):
    for kind, pattern in (('syslog', SYSLOG), ('iso', ISO), ('access', NGINX)):
        match = pattern.match(line)
        if not match:
            continue
        d = match.groupdict()
        if kind == 'access':
            status = int(d['status'])
            msg = f'{d["request"]} — HTTP {status}'
            return dict(line=n, date=d['date'], host='—', service='nginx', message=msg,
                        severity=_severity(msg, 'nginx', status), ip=d['ip'], user=None,
                        kind='nginx', status=status)
        msg = d['msg']
        user = USER_RE.search(msg)
        return dict(line=n, date=d['date'], host=d['host'], service=d['service'],
                    message=msg, severity=_severity(msg, d['service']), ip=_ip(msg),
                    user=user.group(1) if user else None, kind=kind, status=None)
    return dict(line=n, date='—', host='—', service='sin identificar', message=line,
                severity=_severity(line, ''), ip=_ip(line), user=None, kind='generic', status=None)


def analyze(text, *, severity='all', service='', term='', max_events=MAX_EVENTS):
    """Devuelve contadores generales y una muestra filtrada; no conserva datos."""
    if severity not in ('all', 'info', 'warning', 'critical'):
        raise ValueError('Nivel de gravedad no válido')
    if len(service) > 100 or len(term) > 150:
        raise ValueError('Filtro demasiado largo')
    lines = text.splitlines()
    if len(lines) > MAX_LINES:
        raise ValueError(f'El archivo supera el límite de {MAX_LINES:,} líneas')
    counters = Counter()
    services = Counter()
    ips = Counter()
    users = Counter()
    rules = Counter()
    formats = Counter()
    days = Counter()
    events = []
    matches = 0
    for n, raw in enumerate(lines, start=1):
        if not raw.strip():
            continue
        ev = _event(raw.strip(), n)
        counters[ev['severity']] += 1
        services[ev['service']] += 1
        formats[ev['kind']] += 1
        if ev['ip']:
            ips[ev['ip']] += 1
        if ev['user']:
            users[ev['user']] += 1
        for key, _, _, pattern in RULES:
            if pattern.search(ev['message']):
                rules[key] += 1
        if ev['kind'] == 'iso':
            days[ev['date'][:10]] += 1
        if (severity != 'all' and ev['severity'] != severity
                or service and service.casefold() not in ev['service'].casefold()
                or term and term.casefold() not in raw.casefold()):
            continue
        matches += 1
        if len(events) < max_events:
            ev['message'] = REDACT.sub(lambda m: f'{m.group(1)}=[OCULTO]', ev['message'])[:800]
            events.append(ev)
    labels = dict((key, label) for key, label, _, _ in RULES)
    return dict(total=sum(counters.values()), matched=matches, displayed=len(events),
                truncated=matches > len(events), levels=dict(counters),
                top_services=services.most_common(8), top_ips=ips.most_common(8),
                top_users=users.most_common(8),
                detections=[(labels[k], v) for k, v in rules.most_common()],
                formats=dict(formats), days=sorted(days.items()), events=events)
