"""Os testes rodam no Postgres: o SQLite não reproduz a concorrência."""
import os
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

DEFAULT_URL = 'postgresql://volei:volei@localhost:5433/volei_test'
TEST_URL = make_url(os.environ.get('TEST_DATABASE_URL', DEFAULT_URL))

# Os testes apagam as tabelas: nunca rodar em um banco que não seja de teste.
if not (TEST_URL.database or '').endswith('_test'):
    pytest.exit(
        f'Banco "{TEST_URL.database}" recusado: o nome precisa terminar em _test',
        returncode=2,
    )


def _create_test_database():
    engine = create_engine(TEST_URL.set(database='postgres'), isolation_level='AUTOCOMMIT')
    with engine.connect() as conn:
        exists = conn.execute(
            text('SELECT 1 FROM pg_database WHERE datname = :name'),
            {'name': TEST_URL.database},
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{TEST_URL.database}"'))
    engine.dispose()


_create_test_database()

# Precisa ser definido antes de importar o app, que lê a URL na importação.
os.environ['DATABASE_URL'] = TEST_URL.render_as_string(hide_password=False)

import app as app_module  # noqa: E402
from models import Registration, User, db  # noqa: E402


@pytest.fixture
def app(monkeypatch):
    flask_app = app_module.app
    flask_app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    monkeypatch.setattr(app_module, 'is_list_open', lambda game_date: True)
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
    yield flask_app
    with flask_app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def make_users(app):
    def _make(count, prefix='jogador'):
        with app.app_context():
            users = [
                User(username=f'{prefix}{i}', password='x', name=f'{prefix} {i}')
                for i in range(count)
            ]
            db.session.add_all(users)
            db.session.commit()
            return [u.id for u in users]
    return _make


@pytest.fixture
def fill_list(app):
    """Grava uma lista já consistente, na ordem dos usuários recebidos."""
    def _fill(game_date, user_ids):
        start = datetime.now(timezone.utc) - timedelta(hours=1)
        with app.app_context():
            for i, user_id in enumerate(user_ids):
                confirmed = i < 22
                db.session.add(Registration(
                    user_id=user_id,
                    name=f'jogador {user_id}',
                    registration_time=start + timedelta(seconds=i),
                    game_date=game_date,
                    status='CONFIRMADO' if confirmed else 'LISTA_ESPERA',
                    position=i + 1 if confirmed else i - 21,
                ))
            db.session.commit()
    return _fill
