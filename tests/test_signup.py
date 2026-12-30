from concurrent.futures import ThreadPoolExecutor, TimeoutError
from datetime import datetime, timezone

import pytest

from app import lock_game_date
from helpers import GAME_DATE, positions, post, read_list, run_together
from models import Registration, db


def test_abertura_com_30_inscricoes_simultaneas(app, make_users):
    users = make_users(30)

    run_together([lambda u=u: post(app, '/register', u) for u in users])

    assert positions(read_list(app, 'CONFIRMADO')) == list(range(1, 23))
    assert positions(read_list(app, 'LISTA_ESPERA')) == list(range(1, 9))


def test_disputa_pela_ultima_vaga(app, make_users, fill_list):
    users = make_users(23)
    fill_list(GAME_DATE, users[:21])

    run_together([lambda u=u: post(app, '/register', u) for u in users[21:]])

    main, waiting = read_list(app, 'CONFIRMADO'), read_list(app, 'LISTA_ESPERA')
    assert positions(main) == list(range(1, 23))
    assert positions(waiting) == [1]
    assert {main[-1][1], waiting[0][1]} == set(users[21:])


def test_lista_completa_recusa_inscricao(app, make_users, fill_list):
    users = make_users(73)
    fill_list(GAME_DATE, users[:72])

    assert post(app, '/register', users[72]) == ['Todas as vagas preenchidas']

    assert len(read_list(app, 'CONFIRMADO')) == 22
    assert len(read_list(app, 'LISTA_ESPERA')) == 50


def test_cancelamento_no_meio_reordena(app, make_users, fill_list):
    users = make_users(10)
    fill_list(GAME_DATE, users)

    post(app, '/cancel', users[3])

    remaining = users[:3] + users[4:]
    assert read_list(app, 'CONFIRMADO') == list(enumerate(remaining, start=1))


def test_cancelamento_promove_primeiro_da_espera(app, make_users, fill_list):
    users = make_users(25)
    fill_list(GAME_DATE, users)

    post(app, '/cancel', users[0])

    assert read_list(app, 'CONFIRMADO') == list(enumerate(users[1:23], start=1))
    assert read_list(app, 'LISTA_ESPERA') == [(1, users[23]), (2, users[24])]


@pytest.mark.parametrize('rodada', range(10))
def test_cancelamento_e_inscricao_simultaneos(app, make_users, fill_list, rodada):
    users = make_users(23)
    fill_list(GAME_DATE, users[:22])

    run_together([
        lambda: post(app, '/cancel', users[0]),
        lambda: post(app, '/register', users[22]),
    ])

    assert read_list(app, 'CONFIRMADO') == list(enumerate(users[1:], start=1))
    assert read_list(app, 'LISTA_ESPERA') == []


def test_cancelamento_enxerga_inscricao_em_andamento(app, make_users, fill_list):
    """O cancelamento espera a inscrição terminar e promove quem acabou de entrar."""
    users = make_users(23)
    fill_list(GAME_DATE, users[:22])

    with ThreadPoolExecutor(max_workers=1) as pool, app.app_context():
        lock_game_date(GAME_DATE)
        cancel = pool.submit(post, app, '/cancel', users[0])
        with pytest.raises(TimeoutError):
            cancel.result(timeout=0.5)
        db.session.add(Registration(
            user_id=users[22], name='ultimo', game_date=GAME_DATE,
            registration_time=datetime.now(timezone.utc),
            status='LISTA_ESPERA', position=1,
        ))
        db.session.commit()
        cancel.result(timeout=10)

    assert read_list(app, 'CONFIRMADO') == list(enumerate(users[1:], start=1))
    assert read_list(app, 'LISTA_ESPERA') == []
