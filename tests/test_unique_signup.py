from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

import app as app_module
from helpers import GAME_DATE, OTHER_DATE, post, read_list, run_together
from models import Registration, db

DUPLICATE = 'Você já está inscrito para este dia'
SUCCESS = 'Inscrição realizada com sucesso!'
GENERIC_ERROR = 'Ocorreu um erro ao realizar a inscrição. Tente novamente.'


def test_banco_recusa_duplicata(app, make_users, fill_list):
    [user] = make_users(1)
    fill_list(GAME_DATE, [user])

    with pytest.raises(IntegrityError, match='uq_registration_user_game_date'):
        fill_list(GAME_DATE, [user])


def test_envios_simultaneos_da_mesma_pessoa(app, make_users):
    [user] = make_users(1)

    messages = run_together([lambda: post(app, '/register', user)] * 8)

    assert read_list(app, 'CONFIRMADO') == [(1, user)]
    assert read_list(app, 'LISTA_ESPERA') == []
    assert sorted(messages) == sorted([[SUCCESS]] + [[DUPLICATE]] * 7)


def test_mesma_pessoa_em_datas_diferentes(app, make_users):
    [user] = make_users(1)

    assert post(app, '/register', user, GAME_DATE) == [SUCCESS]
    assert post(app, '/register', user, OTHER_DATE) == [SUCCESS]


def test_duplicata_barrada_so_pelo_banco(app, make_users, monkeypatch):
    """Simula outro código que grava sem usar o lock, logo após a leitura."""
    [user] = make_users(1)

    class RacingDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            # Chamado entre a leitura da lista e a gravação da inscrição
            with db.engine.begin() as conn:
                conn.execute(Registration.__table__.insert().values(
                    user_id=user, name='x', game_date=GAME_DATE, position=1,
                    status='CONFIRMADO', registration_time=datetime.now(timezone.utc),
                ))
            return datetime.now(tz)

    monkeypatch.setattr(app_module, 'datetime', RacingDatetime)

    assert post(app, '/register', user) == [DUPLICATE]
    assert read_list(app, 'CONFIRMADO') == [(1, user)]


def test_outra_falha_de_integridade_mantem_erro_generico(app):
    usuario_inexistente = 999

    assert post(app, '/register', usuario_inexistente) == [GENERIC_ERROR]
    assert read_list(app, 'CONFIRMADO') == []
