from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

from models import Registration

GAME_DATE = date(2030, 1, 10)
OTHER_DATE = date(2030, 1, 11)


def post(app, path, user_id, game_date=GAME_DATE):
    """Envia o pedido como o usuário e devolve as mensagens exibidas."""
    client = app.test_client()
    with client.session_transaction() as session:
        session['user_id'] = user_id
        session['name'] = f'jogador {user_id}'
    client.post(path, data={'game_date': game_date.isoformat()})
    with client.session_transaction() as session:
        return [message for _, message in session.get('_flashes', [])]


def run_together(calls):
    """Executa todas as chamadas ao mesmo tempo, na ordem dos resultados."""
    barrier = Barrier(len(calls))

    def run(call):
        barrier.wait(timeout=30)
        return call()

    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        return [f.result(timeout=60) for f in [pool.submit(run, c) for c in calls]]


def read_list(app, status, game_date=GAME_DATE):
    """Devolve [(posição, user_id)] da lista pedida."""
    with app.app_context():
        rows = Registration.query.filter_by(
            game_date=game_date, status=status
        ).order_by(Registration.position, Registration.id).all()
        return [(r.position, r.user_id) for r in rows]


def positions(entries):
    return [position for position, _ in entries]
