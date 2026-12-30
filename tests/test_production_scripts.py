from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg2
import pytest

from helpers import GAME_DATE, OTHER_DATE
from models import Registration, db

SCRIPTS = Path(__file__).parent.parent / 'scripts'
START = datetime(2030, 1, 9, 15, 0, tzinfo=timezone.utc)


@pytest.fixture
def old_database(app, make_users):
    """Banco como o de produção hoje: sem a restrição e com duplicatas."""
    users = make_users(25)
    with app.app_context():
        db.session.execute(db.text(
            'ALTER TABLE registration DROP CONSTRAINT uq_registration_user_game_date'
        ))

        def add(user_id, seconds, position, game_date=GAME_DATE, status='CONFIRMADO'):
            db.session.add(Registration(
                user_id=user_id, name=f'jogador {user_id}', game_date=game_date,
                registration_time=START + timedelta(seconds=seconds),
                status=status, position=position,
            ))

        # A duplicata do primeiro é gravada antes da original: o id não decide
        add(users[0], seconds=100, position=1)
        for i, user_id in enumerate(users[:24]):
            add(user_id, seconds=i, position=1)
        # Outra data, sem duplicatas: não pode mudar, mesmo com posições estranhas
        add(users[0], seconds=0, position=7, game_date=OTHER_DATE)
        add(users[24], seconds=1, position=9, game_date=OTHER_DATE, status='LISTA_ESPERA')
        db.session.commit()
    return users


def run_script(app, name):
    with app.app_context():
        url = db.engine.url.render_as_string(hide_password=False)
    conn = psycopg2.connect(url)
    conn.autocommit = True  # o próprio script controla a transação
    try:
        with conn.cursor() as cursor:
            cursor.execute((SCRIPTS / name).read_text())
            return cursor.fetchall() if cursor.description else None
    finally:
        conn.close()


def snapshot(app):
    with app.app_context():
        return [
            (r.id, r.user_id, r.game_date, r.status, r.position)
            for r in Registration.query.order_by(Registration.id)
        ]


def test_consulta_lista_duplicatas(app, old_database):
    before = snapshot(app)
    original_id = before[1][0]

    rows = run_script(app, 'find_duplicate_signups.sql')

    user = old_database[0]
    assert rows == [(GAME_DATE, user, f'jogador {user}', 2, original_id)]
    assert snapshot(app) == before


def test_script_limpa_recalcula_e_cria_restricao(app, old_database):
    before = snapshot(app)

    run_script(app, 'fix_duplicate_signups.sql')

    after = snapshot(app)
    affected = [row for row in after if row[2] == GAME_DATE]
    assert before[0][0] not in [row[0] for row in after]
    assert [(row[1], row[3], row[4]) for row in affected] == [
        (user_id, 'CONFIRMADO', i + 1) if i < 22 else (user_id, 'LISTA_ESPERA', i - 21)
        for i, user_id in enumerate(old_database[:24])
    ]
    assert [r for r in after if r[2] == OTHER_DATE] == [r for r in before if r[2] == OTHER_DATE]
    assert run_script(app, 'find_duplicate_signups.sql') == []
    with app.app_context():
        constraints = db.inspect(db.engine).get_unique_constraints('registration')
    assert [c['name'] for c in constraints] == ['uq_registration_user_game_date']


def test_script_nao_aplica_nada_em_caso_de_erro(app, old_database):
    with app.app_context():
        # Ocupa o nome da restrição para que o último passo falhe
        db.session.execute(db.text(
            'ALTER TABLE registration ADD CONSTRAINT uq_registration_user_game_date CHECK (true)'
        ))
        db.session.commit()
    before = snapshot(app)

    with pytest.raises(psycopg2.Error):
        run_script(app, 'fix_duplicate_signups.sql')

    assert snapshot(app) == before
