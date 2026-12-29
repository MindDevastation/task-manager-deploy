"""Configuration checks never access an external database."""
import os
import secrets
import subprocess
import sys
from unittest import TestCase


CONFIG_KEYS = (
    'DJANGO_SETTINGS_MODULE', 'SECRET_KEY', 'ALLOWED_HOSTS', 'DEBUG',
    'RENDER_EXTERNAL_HOSTNAME', 'TRUST_PROXY_SSL_HEADER', 'CSRF_TRUSTED_ORIGINS',
    'POSTGRES_DB', 'POSTGRES_DB_PORT', 'POSTGRES_PASSWORD', 'POSTGRES_USER',
    'POSTGRES_HOST', 'POSTGRES_SSLROOTCERT', 'POSTGRES_SSLMODE', 'EMAIL_BACKEND',
    'DB_SQLITE_PATH', 'DB_ENGINE', 'DB_NAME', 'DB_USERNAME',
)


class SplitSettingsTests(TestCase):
    def execute(self, script, **overrides):
        env = {key: value for key, value in os.environ.items() if key not in CONFIG_KEYS}
        env.update(DJANGO_SETTINGS_MODULE='core.settings.prod',
                   SECRET_KEY=secrets.token_urlsafe(48), ALLOWED_HOSTS='example.test',
                   DEBUG='true', POSTGRES_DB='test_only', POSTGRES_USER='demo_user',
                   POSTGRES_PASSWORD=secrets.token_urlsafe(20), POSTGRES_HOST='example.invalid',
                   POSTGRES_DB_PORT='5432')
        env.update(overrides)
        # No connection may be opened, even if settings import logic regresses.
        prefix = """from unittest.mock import patch
with patch('socket.create_connection', side_effect=AssertionError('network attempted')), \\
     patch('socket.socket.connect', side_effect=AssertionError('network attempted')), \\
     patch('psycopg2.connect', side_effect=AssertionError('database attempted')):
"""
        script = prefix + '\n'.join('    ' + line for line in script.splitlines())
        return subprocess.run([sys.executable, '-c', script], env=env,
                              text=True, capture_output=True)

    def test_prod_requires_strong_key(self):
        for key in ('', 'short', 'x' * 60):
            with self.subTest(key_length=len(key)):
                result = self.execute('from core.settings import prod', SECRET_KEY=key)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('SECRET_KEY', result.stderr)

    def test_prod_requires_explicit_hosts(self):
        for host in ('', '*', '*.example.test'):
            with self.subTest(host=host):
                result = self.execute('from core.settings import prod', ALLOWED_HOSTS=host)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('ALLOWED_HOSTS', result.stderr)

    def test_prod_requires_each_postgres_field(self):
        for key in ('POSTGRES_DB', 'POSTGRES_USER', 'POSTGRES_PASSWORD',
                    'POSTGRES_HOST', 'POSTGRES_DB_PORT'):
            with self.subTest(field=key):
                result = self.execute('from core.settings import prod', **{key: ''})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(key, result.stderr)

    def test_prod_rejects_invalid_port(self):
        for port in ('not-a-port', '0', '65536'):
            with self.subTest(port=port):
                result = self.execute('from core.settings import prod', POSTGRES_DB_PORT=port)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('POSTGRES_DB_PORT', result.stderr)

    def test_production_config_and_postgres_tls(self):
        script = """import django
from django.conf import settings
from django.db import connections
django.setup()
assert not settings.DEBUG
assert settings.SECURE_SSL_REDIRECT and settings.SESSION_COOKIE_SECURE and settings.CSRF_COOKIE_SECURE
assert settings.SECURE_PROXY_SSL_HEADER == ('HTTP_X_FORWARDED_PROTO', 'https')
assert settings.EMAIL_BACKEND.endswith('dummy.EmailBackend')
config = connections['default'].settings_dict
assert config['ENGINE'] == 'django.db.backends.postgresql'
assert config['HOST'] == 'example.invalid' and config['PORT'] == 5432
assert config['OPTIONS']['sslmode'] == 'verify-full'
assert config['OPTIONS']['sslrootcert'] == '/synthetic/ca.pem'
assert connections['default'].connection is None
"""
        result = self.execute(script, TRUST_PROXY_SSL_HEADER='true',
                              POSTGRES_SSLROOTCERT='/synthetic/ca.pem', POSTGRES_SSLMODE='disable')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_dev_remains_sqlite_and_never_uses_postgres_credentials(self):
        script = """from django.conf import settings
assert settings.DATABASES['default']['ENGINE'] == 'django.db.backends.sqlite3'
assert settings.DATABASES['default']['NAME'] == '/tmp/synthetic-test.sqlite3'
"""
        result = self.execute(script, DJANGO_SETTINGS_MODULE='core.settings.dev',
                              DB_SQLITE_PATH='/tmp/synthetic-test.sqlite3',
                              DB_ENGINE='postgresql', DB_NAME='ignored', DB_USERNAME='ignored')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_wsgi_and_asgi_use_production_and_import_without_network(self):
        for module in ('core.wsgi', 'core.asgi'):
            with self.subTest(module=module):
                script = f"""import importlib, os
os.environ.pop('DJANGO_SETTINGS_MODULE', None)
module = importlib.import_module('{module}')
assert callable(module.application)
assert os.environ['DJANGO_SETTINGS_MODULE'] == 'core.settings.prod'
"""
                result = self.execute(script)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_wsgi_default_fails_closed_without_production_secret(self):
        result = self.execute("import os\nos.environ.pop('DJANGO_SETTINGS_MODULE', None)\nimport core.wsgi", SECRET_KEY='')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('SECRET_KEY', result.stderr)
