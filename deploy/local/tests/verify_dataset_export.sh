#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Proves the scientific package of an edition: complete, consistent, private and
# deterministic, with the same scenario fingerprint the curation tool computes.
#
# Runs after the rehearsals in the acceptance suite, which leave a finished
# execution with teams, submissions and activity in the database.

set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"

workspace=$(mktemp -d)
trap 'rm -rf "$workspace"' EXIT

chave=$(hikari_mariadb -N -B -e \
  "SELECT \`key\` FROM hikari_competition_runs WHERE starts_at IS NOT NULL ORDER BY id DESC LIMIT 1;" | tr -d '[:space:]')
[[ -n "$chave" ]] || { echo "FAIL: no execution with a start to export"; exit 1; }
echo "== exporting execution $chave twice =="
bash "$LOCAL_DIR/scripts/exportar_dados_da_edicao.sh" "$chave" "$workspace/primeira" > /dev/null
bash "$LOCAL_DIR/scripts/exportar_dados_da_edicao.sh" "$chave" "$workspace/segunda" > /dev/null
pacote=$(ls "$workspace"/primeira/hikari-*-dados-v*.zip)
[[ -s "$workspace/primeira/hikari-$chave-correspondencia-PRIVADA.csv" ]] \
  || { echo "FAIL: private correspondence was not written"; exit 1; }
echo "PASS: package and private correspondence written"

hikari_compose cp "$pacote" ctfd:/tmp/pacote-em-teste.zip > /dev/null
hikari_compose cp "$(ls "$workspace"/segunda/hikari-*-dados-v*.zip)" ctfd:/tmp/pacote-repetido.zip > /dev/null
validacao=$(hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python - <<'PY' 2>/dev/null
import hashlib, json, zipfile
from CTFd import create_app

app = create_app()
with app.app_context():
    from CTFd.models import Teams, Users
    from CTFd.plugins.hikari_plugin.hikari_dataset import TABELAS
    from CTFd.plugins.hikari_plugin.hikari_dataset.esquema import Edicao

    def conteudo(caminho):
        with zipfile.ZipFile(caminho) as arquivo:
            return {nome.split("/", 1)[1]: arquivo.read(nome) for nome in arquivo.namelist()}

    pacote, repetido = conteudo("/tmp/pacote-em-teste.zip"), conteudo("/tmp/pacote-repetido.zip")
    esperados = {f"{nome}.jsonl" for nome in TABELAS} | {"edicao.json", "dicionario.md", "LEIAME.md", "manifesto.json"}
    assert set(pacote) == esperados, f"FAIL: files differ: {set(pacote) ^ esperados}"
    print("PASS: every table, the edition sheet, the dictionary and the manifest are present")

    manifesto = json.loads(pacote["manifesto.json"])
    for nome, ficha in manifesto["arquivos"].items():
        assert hashlib.sha256(pacote[nome]).hexdigest() == ficha["sha256"], f"FAIL: checksum of {nome}"
    print("PASS: manifest checksums match the files")

    edicao = Edicao.parse_raw(pacote["edicao.json"])
    for nome, modelo in TABELAS.items():
        linhas = [linha for linha in pacote[f"{nome}.jsonl"].decode().splitlines() if linha]
        for linha in linhas:
            modelo.parse_raw(linha)
        assert edicao.contagens[nome] == len(linhas), f"FAIL: count of {nome}"
    print("PASS: every line validates against the schema and matches the edition counts")

    for nome in ("competidores", "submissoes", "eventos"):
        assert edicao.contagens[nome] > 0, f"FAIL: {nome} is empty; the rehearsal data did not reach the package"
    print(f"PASS: {edicao.contagens['competidores']} competitors, {edicao.contagens['submissoes']} submissions, "
          f"{edicao.contagens['eventos']} events exported")

    assert edicao.aulas in ("never", "after_end", "during"), f"FAIL: lesson policy {edicao.aulas!r} not recorded"
    print(f"PASS: the edition sheet records the lesson policy ({edicao.aulas}) and "
          f"{edicao.contagens['aulas_abertas']} lesson openings")

    from CTFd.plugins.hikari_plugin.hikari_consentimento import servico as termo
    from CTFd.plugins.hikari_plugin.hikari_dataset import extracao
    contas = extracao.contas_de_competidores()
    aceitaram = termo.contas_que_aceitaram()
    com_aceite = sum(conta.conta_id in aceitaram for conta in contas)
    assert edicao.consentimento == "platform" and edicao.versao_do_termo == termo.VERSAO_DO_TERMO, \
        f"FAIL: consent mode {edicao.consentimento!r} / term {edicao.versao_do_termo!r}"
    assert edicao.contagens["competidores"] == com_aceite, \
        f"FAIL: {edicao.contagens['competidores']} competitors exported, {com_aceite} accepted the term"
    assert edicao.sem_aceite == len(contas) - com_aceite, f"FAIL: sem_aceite {edicao.sem_aceite}"
    print(f"PASS: only the {com_aceite} competitors who accepted the term are exported; "
          f"{edicao.sem_aceite} left out and counted")

    texto = b"".join(pacote.values()).decode()
    competidores = Users.query.filter_by(type="user").all()
    nomes = [pessoa.name for pessoa in competidores] + [equipe.name for equipe in Teams.query.all()]
    vazados = [nome for nome in nomes if len(nome) >= 4 and f'"{nome}"' in texto]
    assert not vazados, f"FAIL: account or team names in the package: {vazados[:5]}"
    emails = [pessoa.email for pessoa in competidores if pessoa.email]
    assert not [email for email in emails if email in texto], "FAIL: e-mail addresses in the package"
    print("PASS: no account name, team name or e-mail address in the package")

    tabelas = [f"{nome}.jsonl" for nome in TABELAS]
    assert all(pacote[nome] == repetido[nome] for nome in tabelas), "FAIL: two exports differ"
    print("PASS: exporting twice gives identical tables and pseudonyms")

    from CTFd.plugins.hikari_plugin.hikari_challenge_library.exporter import export_library
    with open("/tmp/biblioteca-em-teste.zip", "wb") as arquivo:
        arquivo.write(export_library("verificacao", "Verificação"))
    print(f"IMPRESSAO {edicao.cenario.impressao}")
PY
)
grep -E '^(PASS|FAIL)' <<< "$validacao"
impressao_do_pacote=$(grep '^IMPRESSAO' <<< "$validacao" | cut -d' ' -f2)
[[ -n "$impressao_do_pacote" ]] || { echo "FAIL: package validation did not finish"; echo "$validacao" | tail -5; exit 1; }
hikari_compose cp ctfd:/tmp/biblioteca-em-teste.zip "$workspace/biblioteca.zip" > /dev/null
impressao_da_curadoria=$(python3 "$LOCAL_DIR/curadoria/impressao_do_pacote.py" "$workspace/biblioteca.zip")
[[ "$impressao_do_pacote" == "$impressao_da_curadoria" ]] \
  || { echo "FAIL: scenario fingerprint $impressao_do_pacote differs from curation $impressao_da_curadoria"; exit 1; }
echo "PASS: scenario fingerprint matches the curation tool ($impressao_da_curadoria)"
hikari_compose exec -T -u root ctfd rm -f /tmp/pacote-em-teste.zip /tmp/pacote-repetido.zip /tmp/biblioteca-em-teste.zip

echo
echo "Scientific package verified."
