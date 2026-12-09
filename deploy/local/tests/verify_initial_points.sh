#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# The training instance gives each new competitor starting points so paid hints
# can be opened from the first minute; the competition gives none. Both sides
# are checked: the setting on grants the award, the setting off grants nothing.

set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

resultado=$(hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python - <<'PY' 2>/dev/null | grep -E '^(PASS|FAIL)'
import secrets
from CTFd import create_app

app = create_app()
with app.app_context():
    from CTFd.models import Awards, Teams, Users, db
    from CTFd.utils import get_config, set_config
    from CTFd.plugins.hikari_plugin import hikari_pontos_iniciais as pontos

    original = get_config(pontos.CHAVE)
    modo = get_config("user_mode")

    def nova_participacao(nome):
        """Conta e, no modo por equipes, a equipe que ela cria como capitã."""
        conta = Users(name=nome, email=f"{nome}@example.com", password=secrets.token_hex(12), verified=True)
        db.session.add(conta)
        db.session.commit()
        equipe = None
        if modo == "teams":
            equipe = Teams(name=f"equipe-{nome}", password=secrets.token_hex(12), captain_id=conta.id)
            db.session.add(equipe)
            db.session.commit()
            conta.team_id = equipe.id
            db.session.commit()
        return conta, equipe

    def saldo(conta, equipe):
        return equipe.get_score(admin=True) if equipe else conta.get_score(admin=True)

    criadas = []
    try:
        set_config(pontos.CHAVE, "300")
        conta, equipe = nova_participacao("pontos-iniciais-ligado")
        criadas.append((conta, equipe))
        print(f"PASS: with the setting on, a new {'team' if equipe else 'competitor'} starts with 300 points"
              if saldo(conta, equipe) == 300 else f"FAIL: with the setting on, the balance is {saldo(conta, equipe)}")
        set_config(pontos.CHAVE, "0")
        conta, equipe = nova_participacao("pontos-iniciais-desligado")
        criadas.append((conta, equipe))
        print("PASS: with the setting off, nobody starts with points" if saldo(conta, equipe) == 0
              else f"FAIL: with the setting off, the balance is {saldo(conta, equipe)}")
    finally:
        for conta, equipe in criadas:
            Awards.query.filter_by(user_id=conta.id).delete()
            conta.team_id = None
            db.session.commit()
            if equipe:
                db.session.delete(equipe)
            db.session.delete(conta)
        db.session.commit()
        set_config(pontos.CHAVE, original or "0")
PY
)
echo "$resultado"
[[ "$(grep -c '^PASS' <<< "$resultado")" == 2 ]] || { echo "FAIL: the starting points check failed"; exit 1; }
