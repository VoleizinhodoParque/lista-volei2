import pytest
from flask import Flask
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app import lock_game_date
from helpers import GAME_DATE, OTHER_DATE
from models import db


@pytest.fixture
def locked_date(app):
    """Mantém GAME_DATE bloqueada por outra sessão durante o teste."""
    with app.app_context():
        lock_game_date(GAME_DATE)
        yield
        db.session.rollback()


def test_mesma_data_espera(app, locked_date):
    with app.app_context():
        db.session.execute(text("SET LOCAL lock_timeout = '300ms'"))
        with pytest.raises(OperationalError, match='lock timeout'):
            lock_game_date(GAME_DATE)


def test_data_diferente_nao_espera(app, locked_date):
    with app.app_context():
        db.session.execute(text("SET LOCAL lock_timeout = '300ms'"))
        lock_game_date(OTHER_DATE)


def test_rollback_solta_o_lock(app):
    with app.app_context():
        lock_game_date(GAME_DATE)
        db.session.rollback()
        with app.app_context():
            db.session.execute(text("SET LOCAL lock_timeout = '300ms'"))
            lock_game_date(GAME_DATE)


def test_sqlite_e_ignorado():
    sqlite_app = Flask('sqlite_app')
    sqlite_app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    db.init_app(sqlite_app)
    with sqlite_app.app_context():
        lock_game_date(GAME_DATE)
