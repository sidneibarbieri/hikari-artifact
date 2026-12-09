#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# O certificado de participação sai só para quem atuou na prova e respondeu o
# questionário, e só depois do encerramento. Quem o recebe confere pelo código.
# A conferência anda pelo caminho real: a execução começa e termina em
# Execuções, o competidor abre um desafio durante a prova e responde depois.

set -euo pipefail

CTFD_URL=${CTFD_URL:-http://localhost:8000}
ADMIN_EMAIL=${ADMIN_EMAIL:-admin@hikari.local}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-hikari_comp@2026}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOCAL_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
source "$LOCAL_DIR/lib/compose.sh"
source "$SCRIPT_DIR/lib/execucao.sh"

stamp=$(date +%s)
admin_jar=$(mktemp)
competidor_jar=$(mktemp)
pagina=$(mktemp)
trap 'rm -f "$admin_jar" "$competidor_jar" "$pagina"' EXIT

consultar() {
  hikari_mariadb -N -B -e "$1" | tr -d '[:space:]'
}

abrir() {
  curl -sS -c "$competidor_jar" -b "$competidor_jar" -o "$pagina" -w '%{http_code}' "$CTFD_URL$1"
}

enviar() {
  local caminho=$1
  shift
  abrir "$caminho" > /dev/null
  curl -sS -c "$competidor_jar" -b "$competidor_jar" -o "$pagina" -w '%{http_code}' -X POST "$CTFD_URL$caminho" \
    --data-urlencode "nonce=$(execucao_nonce_da_pagina "$pagina")" "$@"
}

exigir_na_pagina() {
  grep -q "$1" "$pagina" || { echo "FAIL: $2"; exit 1; }
  echo "PASS: $2"
}

echo "== regras sem banco: quem pode emitir e que nome se imprime =="
hikari_compose exec -T ctfd env PYTHONPATH=/opt/CTFd python - <<'PY' | grep -E '^(PASS|FAIL)'
from CTFd import create_app

# Os módulos do CTFd consultam a aplicação corrente já ao serem importados.
app = create_app()
app.app_context().push()

from pydantic import ValidationError

from CTFd.plugins.hikari_plugin.hikari_certificates.dto import NomeCompleto, SituacaoDoParticipante
from CTFd.plugins.hikari_plugin.hikari_certificates.policy import elegibilidade


def exigir(condicao, mensagem):
    print(f"{'PASS' if condicao else 'FAIL'}: {mensagem}", flush=True)
    if not condicao:
        raise SystemExit(1)


def recusa(nome):
    try:
        NomeCompleto(valor=nome)
    except ValidationError:
        return True
    return False


tudo = dict(competicao_encerrada=True, tem_equipe=True, atuou_na_prova=True, respondeu_questionario=True)
exigir(elegibilidade(SituacaoDoParticipante(**tudo)).pode_emitir, "cumpridas as quatro condições, emite")
for condicao in tudo:
    faltando = elegibilidade(SituacaoDoParticipante(**{**tudo, condicao: False}))
    exigir(not faltando.pode_emitir and len(faltando.pendencias) == 1, f"sem {condicao}, não emite e diz por quê")
exigir(NomeCompleto(valor="  Maria   da  Silva ").valor == "Maria da Silva", "espaços do nome são normalizados")
exigir(NomeCompleto(valor="Joaquim Ângelo da Conceição").valor == "Joaquim Ângelo da Conceição", "acentos são aceitos")
exigir(NomeCompleto(valor="Joana D'Arc Sant'Anna").valor.startswith("Joana"), "apóstrofo em nome é aceito")
from CTFd.plugins.hikari_plugin.hikari_certificates.service import duracao

from flask import session

DURACOES = {"pt_BR": ["6 horas", "45 minutos", "1 hora e 30 minutos", "0 minutos"],
            "en": ["6 hours", "45 minutes", "1 hour and 30 minutes", "0 minutes"]}
for idioma, esperado in DURACOES.items():
    with app.test_request_context("/"):
        session["hikari_idioma"] = idioma
        exigir([duracao(360), duracao(45), duracao(90), duracao(0)] == esperado,
               f"a duração diz a unidade certa ({idioma})")
exigir(recusa("Maria") and recusa("h4ck3r 1337") and recusa("<b>Ana</b> Souza"),
       "apelido, dígitos e marcação não passam como nome")

import os
from CTFd.plugins.hikari_plugin.hikari_certificates.documento import gerar_pdf
from CTFd.plugins.hikari_plugin.hikari_certificates.dto import Certificado
from CTFd.plugins.hikari_plugin.hikari_certificates.service import emissor_desta_instalacao
from CTFd.plugins.hikari_plugin.settings import settings

endereco = "https://prova.exemplo.org/hikari/certificado/verificar/ABC123"
os.environ.pop("HIKARI_CERTIFICATE_ISSUER", None)
os.environ.pop("HIKARI_CERTIFICATE_INSTITUTION", None)
settings.cache_clear()
padrao = emissor_desta_instalacao(endereco)
exigir(padrao.endereco == "prova.exemplo.org", "o endereço de conferência é o domínio em que a instalação responde")
exigir(padrao.nome and not padrao.instituicao, "sem configuração, emite a organização do evento, sem instituição")
os.environ["HIKARI_CERTIFICATE_ISSUER"] = "Organização Exemplo"
os.environ["HIKARI_CERTIFICATE_INSTITUTION"] = "Instituto Exemplo"
settings.cache_clear()
configurado = emissor_desta_instalacao(endereco)
exigir((configurado.nome, configurado.instituicao) == ("Organização Exemplo", "Instituto Exemplo"),
       "quem assina vem da configuração da instalação")
documento = gerar_pdf(Certificado(codigo="ABC123", nome_completo="Maria da Silva", equipe="Equipe",
                                  evento="Prova", data="15/10/2026", duracao="6 horas",
                                  emitido_em="16/10/2026"), configurado, endereco)
exigir(documento.startswith(b"%PDF-"), "o PDF sai com o emissor da instalação")
settings.cache_clear()
PY

curl -sS -c "$admin_jar" -b "$admin_jar" -o "$pagina" "$CTFD_URL/login"
curl -sS -c "$admin_jar" -b "$admin_jar" -o /dev/null -X POST "$CTFD_URL/login" \
  --data-urlencode "name=$ADMIN_EMAIL" --data-urlencode "password=$ADMIN_PASSWORD" \
  --data-urlencode "nonce=$(execucao_nonce_da_pagina "$pagina")"

echo "== durante a prova, o competidor atua =="
execucao=$(iniciar_execucao_de_teste "$admin_jar" "certificado-$stamp")
enviar /register --data-urlencode "name=cert_$stamp" \
  --data-urlencode "email=cert_$stamp@hikari.local" --data-urlencode "password=senha-$stamp" \
  --data-urlencode "hikari_termo_de_pesquisa=aceito" > /dev/null
enviar /teams/new --data-urlencode "name=Equipe Cert $stamp" --data-urlencode "password=senha-$stamp" > /dev/null
competidor=$(consultar "SELECT id FROM users WHERE name='cert_$stamp';")
[[ -n "$competidor" ]] || { echo "FAIL: o competidor de teste não foi criado"; exit 1; }
abrir /api/v1/challenges > /dev/null
desafio=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["data"][0]["id"])' "$pagina")
[[ "$(abrir "/api/v1/challenges/$desafio")" == "200" ]] || { echo "FAIL: o competidor não abriu o desafio"; exit 1; }

abrir /hikari/certificado > /dev/null
exigir_na_pagina "depois do encerramento" "antes do fim, a tela diz que o certificado espera o encerramento"

execucao_acao "$admin_jar" "/admin/hikari/competitions/$execucao/finish" > /dev/null
[[ "$(execucao_situacao "$execucao")" == "finished" ]] || { echo "FAIL: a execução não encerrou"; exit 1; }

echo "== encerrada, o questionário libera o certificado =="
abrir /hikari/certificado > /dev/null
exigir_na_pagina "Responda ao questionário" "sem questionário, a pendência é dita"
[[ "$(enviar /hikari/feedback --data-urlencode "phase=post")" == "302" ]] \
  || { echo "FAIL: o questionário não foi registrado"; exit 1; }
abrir /hikari/certificado > /dev/null
exigir_na_pagina 'name="nome_completo"' "respondido o questionário, a tela pede o nome completo"

enviar /hikari/certificado --data-urlencode "nome_completo=cert" > /dev/null
exigir_na_pagina "certificado-erro" "nome sem sobrenome é recusado na tela"
[[ "$(consultar "SELECT COUNT(*) FROM hikari_participation_certificates WHERE user_id=$competidor;")" == "0" ]] \
  || { echo "FAIL: um nome recusado emitiu certificado"; exit 1; }

[[ "$(enviar /hikari/certificado --data-urlencode "nome_completo=Competidora de Teste")" == "302" ]] \
  || { echo "FAIL: o nome válido não emitiu o certificado"; exit 1; }
abrir /hikari/certificado > /dev/null
exigir_na_pagina "Competidora de Teste" "o certificado traz o nome informado"
exigir_na_pagina "Equipe Cert $stamp" "o certificado traz a equipe"
exigir_na_pagina "threat hunting" "o certificado diz o foco do exercício"
if grep -q "(cert_$stamp)" "$pagina"; then
  echo "FAIL: o certificado imprime o apelido da conta"; exit 1
fi
echo "PASS: o certificado é nominal, sem o apelido"
pdf=$(mktemp)
[[ "$(curl -sS -c "$competidor_jar" -b "$competidor_jar" -o "$pdf" -w '%{http_code} %{content_type}' "$CTFD_URL/hikari/certificado/pdf")" == "200 application/pdf" ]] \
  || { echo "FAIL: o certificado não sai em PDF"; exit 1; }
[[ "$(head -c 5 "$pdf")" == "%PDF-" && $(wc -c < "$pdf") -gt 20000 ]] || { echo "FAIL: o PDF do certificado veio vazio ou inválido"; exit 1; }
rm -f "$pdf"
echo "PASS: o competidor baixa o próprio certificado em PDF"

[[ "$(curl -sS -o /dev/null -w '%{http_code}' "$CTFD_URL/hikari/certificado/pdf")" != "200" ]] \
  || { echo "FAIL: o PDF sai para quem não entrou na conta"; exit 1; }
echo "PASS: sem conta, não há PDF"

echo "== quem recebe confere pelo código =="
codigo=$(hikari_mariadb -N -B -e "SELECT code FROM hikari_participation_certificates WHERE user_id=$competidor;" | tr -d '[:space:]')
publica=$(curl -sS -o "$pagina" -w '%{http_code}' "$CTFD_URL/hikari/certificado/$codigo")
[[ "$publica" == "200" ]] || { echo "FAIL: a verificação pública respondeu $publica"; exit 1; }
exigir_na_pagina "Documento autêntico" "a verificação pública reconhece o código"
[[ "$(curl -sS -o /dev/null -w '%{http_code}' "$CTFD_URL/hikari/certificado/0000-0000-0000")" == "404" ]] \
  || { echo "FAIL: um código inexistente não respondeu 404"; exit 1; }
echo "PASS: código inexistente responde 404"

enviar /hikari/certificado --data-urlencode "nome_completo=Competidora Corrigida" > /dev/null
[[ "$(hikari_mariadb -N -B -e "SELECT code FROM hikari_participation_certificates WHERE user_id=$competidor;" | tr -d '[:space:]')" == "$codigo" ]] \
  || { echo "FAIL: corrigir o nome trocou o código do certificado"; exit 1; }
echo "PASS: corrigir o nome mantém o código já entregue"

echo
echo "Certificado de participação verificado."
