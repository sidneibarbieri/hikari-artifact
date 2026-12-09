#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# A atestação de licença informa e registra, e nunca derruba uma prova.
#
# Um controle comercial que interrompe competição em andamento transfere o
# prejuízo para o titular: quem perde a reputação é quem licenciou. Por isso a
# única recusa possível é abrir uma competição nova, só quando a instalação
# pediu imposição, e a promoção automática de uma execução já agendada segue
# livre. Esta conferência anda por todos esses casos.

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

echo "== a situação da licença é lida da data, não do relógio do teste =="
hikari_compose exec -T ctfd python - <<'PY'
import os
from datetime import date

from CTFd import create_app

aplicacao = create_app()
with aplicacao.app_context():
    from CTFd.plugins.hikari_plugin.settings import settings as ler_ajustes
    from CTFd.plugins.hikari_plugin.hikari_license import service
    from CTFd.plugins.hikari_plugin.hikari_license.dto import (
        A_VENCER, SEM_LICENCA, VENCIDA, VIGENTE)


def com_ambiente(**variaveis):
    for nome, valor in variaveis.items():
        if valor is None:
            os.environ.pop(nome, None)
        else:
            os.environ[nome] = valor
    ler_ajustes.cache_clear()


HOJE = date(2026, 9, 5)
falhas = []


def conferir(rotulo, esperado, obtido):
    if esperado != obtido:
        falhas.append(f"{rotulo}: esperado {esperado!r}, obtido {obtido!r}")


com_ambiente(HIKARI_LICENSED_TO=None, HIKARI_LICENSE_VALID_UNTIL=None,
             HIKARI_LICENSE_STRICT=None)
conferir("sem licença declarada", SEM_LICENCA, service.standing_on(HOJE).status)
conferir("sem licença nunca recusa", False,
         service.refuses_new_competition(service.standing_on(HOJE)))

com_ambiente(HIKARI_LICENSED_TO="Brisanet", HIKARI_LICENSE_VALID_UNTIL="2027-12-31")
conferir("licença longe do vencimento", VIGENTE, service.standing_on(HOJE).status)

com_ambiente(HIKARI_LICENSE_VALID_UNTIL="2026-09-20")
conferir("licença perto do vencimento", A_VENCER, service.standing_on(HOJE).status)
conferir("a vencer não recusa", False,
         service.refuses_new_competition(service.standing_on(HOJE)))

com_ambiente(HIKARI_LICENSE_VALID_UNTIL="2026-08-01")
vencida = service.standing_on(HOJE)
conferir("licença vencida", VENCIDA, vencida.status)
conferir("vencida sem imposição não recusa", False,
         service.refuses_new_competition(vencida))

com_ambiente(HIKARI_LICENSE_STRICT="true")
conferir("vencida com imposição recusa", True,
         service.refuses_new_competition(service.standing_on(HOJE)))

com_ambiente(HIKARI_LICENSED_TO=None, HIKARI_LICENSE_VALID_UNTIL=None,
             HIKARI_LICENSE_STRICT=None)

if falhas:
    for linha in falhas:
        print("FAIL:", linha)
    raise SystemExit(1)
print("PASS: os cinco estados da licença se comportam como declarado")
PY

echo
echo "== a prova em andamento não é interrompida por licença vencida =="
hikari_compose exec -T ctfd python - <<'PY'
import inspect
import os

from CTFd import create_app

aplicacao = create_app()
with aplicacao.app_context():
    from CTFd.plugins.hikari_plugin.settings import settings as ler_ajustes
    from CTFd.plugins.hikari_plugin.hikari_competitions import service

os.environ["HIKARI_LICENSE_VALID_UNTIL"] = "2020-01-01"
os.environ["HIKARI_LICENSE_STRICT"] = "true"
ler_ajustes.cache_clear()

# A guarda pertence à abertura. Qualquer outra função que a consultasse poderia
# derrubar uma prova que já começou, e é isso que esta conferência impede.
ABERTURA = {"schedule_run", "start_run"}
consultam = {
    nome: "_refuse_without_license" in inspect.getsource(funcao)
    for nome, funcao in vars(service).items()
    if inspect.isfunction(funcao) and not nome.startswith("_")
}
indevidas = sorted(n for n, usa in consultam.items() if usa and n not in ABERTURA)
faltantes = sorted(n for n in ABERTURA if not consultam.get(n))

os.environ.pop("HIKARI_LICENSE_VALID_UNTIL", None)
os.environ.pop("HIKARI_LICENSE_STRICT", None)
ler_ajustes.cache_clear()

if indevidas:
    print("FAIL: a licença é consultada fora da abertura:", ", ".join(indevidas))
    raise SystemExit(1)
if faltantes:
    print("FAIL: a abertura não consulta a licença:", ", ".join(faltantes))
    raise SystemExit(1)
print("PASS: só o agendamento e o início consultam a licença;"
      " pausa, retomada, ajuste e sincronização seguem livres")
PY

echo
echo "PASS: a licença informa, registra e recusa abertura — e jamais interrompe"
echo "      uma competição que já está rodando"
