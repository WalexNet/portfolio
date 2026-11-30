# Analizador de logs Linux — integración en Portfolio Web

Versión inicial: análisis de syslog, auth.log, journal exportado en texto y formato Nginx combined.

## Archivos

Los archivos del ZIP conservan rutas desde la raíz de Portfolio Web. Solo añade archivos nuevos; **no sustituye** `app/__init__.py`, `app/templates/tools.html` ni estilos compartidos.

## 1. Registro del blueprint

En `app/__init__.py`, dentro de la función de creación de Flask y junto a los registros de otras herramientas, añade:

```python
from app.tools.log_analyzer import log_analyzer_bp
app.register_blueprint(log_analyzer_bp)
```

Adapta la indentación al bloque existente y evita registrar el mismo blueprint dos veces. El endpoint será `log_analyzer.index`, ruta `/tools/log-analyzer/`.

## 2. Catálogo

En `app/templates/tools.html`, añade la tarjeta siguiendo una tarjeta existente, respetando la cuadrícula, filtros y enlaces a tutoriales. Usa:

- Ruta: `{{ url_for('log_analyzer.index') }}`
- Categoría: Sistemas / Seguridad
- Etiquetas: Linux, Logs, Syslog, SSH, Nginx, Seguridad
- Título: Analizador de logs Linux
- Texto: Analiza registros de Linux, detecta errores, autenticaciones fallidas, eventos críticos y direcciones IP frecuentes.

Para el tutorial futuro: incorpora el slug real en el diccionario `tutorial_slugs` del principio de `tools.html` y muestra «Ver tutorial» solo si está publicado, usando `published_tutorials` como en las demás tarjetas. No inventes el slug antes de publicarlo.

## 3. Verificación esencial

```bash
python -m compileall -q app/tools/log_analyzer
flask routes | grep log_analyzer
pytest -q tests/test_log_analyzer.py
```

No se requieren dependencias adicionales a Flask. Los archivos analizados no se guardan. No se debe subir información sensible o privada a una instalación pública sin autorización. El redactor oculta patrones básicos `token=...`, pero no garantiza anonimización de IP, nombres ni otros secretos.

## Compatibilidad del template

Esta versión usa `{% extends 'base.html' %}` y `{% block content %}` y define un hero local. Si el resto del proyecto emplea otro bloque de contenido o exige el componente compartido `tools/_components/hero.html`, adapta exclusivamente el bloque de Hero al contrato real de ese componente antes de desplegar. No se pudo comprobar el contrato del template compartido en esta sesión.
