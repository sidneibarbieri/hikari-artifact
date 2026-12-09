# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
import json
from flask import Blueprint
from CTFd.plugins import register_plugin_assets_directory
from CTFd.plugins.challenges import CHALLENGE_CLASSES, BaseChallenge
from CTFd.plugins.migrations import upgrade
from CTFd.models import db

from CTFd.utils.uploads import get_uploader

import CTFd.plugins.hikari_plugin.hikari_models as hikari_models
from CTFd.plugins.hikari_plugin.kafka_client import get_producer

from .hikari_waves import liberar_ondas_para

# O produtor do Kafka acumula numa fila local antes de enviar, e essa fila tem
# teto — cem mil mensagens, por padrão. Uma onda maior que isso enche a fila no
# meio do laço e o produtor recusa o resto com BufferError, perdendo a onda
# inteira. `poll` entrega o que já está pronto e abre espaço; é espera por
# vazão, não tratamento de erro, e por isso o laço tem um limite de paciência:
# se nem assim escoar, o erro sobe.
TENTATIVAS_DE_ESCOAMENTO = 60
ESPERA_POR_ESCOAMENTO_EM_SEGUNDOS = 1.0


def publicar_com_espera(producer, topico, conteudo):
    """Publica uma mensagem, aguardando a fila local escoar quando ela enche."""
    for _ in range(TENTATIVAS_DE_ESCOAMENTO):
        try:
            producer.produce(topico, value=conteudo)
            return
        except BufferError:
            producer.poll(ESPERA_POR_ESCOAMENTO_EM_SEGUNDOS)
    raise BufferError(
        # i18n: fora da tela — erro de operação, vai para o log
        f"fila do Kafka continuou cheia após {TENTATIVAS_DE_ESCOAMENTO} tentativas")


def publicar_onda(producer, topico, registros):
    """Publica a onda inteira ou nenhuma parte dela.

    O produtor é compartilhado e a fila local sobrevive à chamada que falhou:
    as mensagens que já entraram continuam lá e são entregues pelo `flush` da
    próxima publicação, somadas às dela. Foi assim que uma onda recusada no
    meio acabou indexada duas vezes. Descartar a fila antes de deixar o erro
    subir é o que torna a falha limpa, e a reserva do desafio, confiável.
    """
    try:
        for registro in registros:
            publicar_com_espera(producer, topico, json.dumps(registro).encode('utf-8'))
        producer.flush()
    except Exception:
        producer.purge(in_queue=True, in_flight=True)
        raise


def registros_do_desafio(desafio_id) -> list:
    """Os eventos que a resolução deste desafio injeta no SIEM, lidos do arquivo enviado."""
    desafio = hikari_models.DesafioHikariModelo.query.get(desafio_id)
    if desafio is None:
        # i18n: fora da tela — erro de operação, vai para o log
        raise ValueError(f"desafio Hikari inexistente: {desafio_id}")
    if desafio.log_filename is None:
        return []
    arquivo = hikari_models.HikariFiles.query.filter_by(filename=desafio.log_filename).one_or_none()
    if arquivo is None:
        # i18n: fora da tela — erro de operação, vai para o log
        raise ValueError(f"arquivo de registros inexistente: {desafio.log_filename}")
    with get_uploader().open(arquivo.location, "r") as conteudo:
        eventos = json.load(conteudo)
    if type(eventos) is not list:
        # i18n: fora da tela — erro de operação, vai para o log
        raise ValueError(f"o arquivo de registros deve conter uma lista JSON: {arquivo.filename}")
    return eventos


def liberar_registros(desafio_id) -> int:
    """Publica no tópico da competição os registros que o desafio guarda; devolve quantos."""
    eventos = registros_do_desafio(desafio_id)
    if eventos:
        publicar_onda(get_producer(), "competition1", eventos)
    return len(eventos)


PASTA_DO_TIPO = "/plugins/hikari_challenge/assets/"
TELAS = ("create", "update", "view")


class DesafioHikari(BaseChallenge):
    """Desafio cuja resolução libera evidência nova no SIEM das equipes."""

    id = name = "hikari"
    templates = {tela: f"{PASTA_DO_TIPO}{tela}.html" for tela in TELAS}
    scripts = {tela: f"{PASTA_DO_TIPO}{tela}.js" for tela in TELAS}
    route = PASTA_DO_TIPO
    blueprint = Blueprint("hikari-challenge", __name__,
                          template_folder="templates", static_folder="assets")
    challenge_model = hikari_models.DesafioHikariModelo

    @classmethod
    def read(cls, challenge):
        desafio = cls.challenge_model.query.get(challenge.id)
        campos = ("id", "name", "value", "description", "connection_info", "next_id",
                  "category", "state", "max_attempts", "type")
        dados = {campo: getattr(desafio, campo) for campo in campos}
        dados["type_data"] = {"id": cls.id, "name": cls.name,
                              "templates": cls.templates, "scripts": cls.scripts}
        return dados

    @classmethod
    def update(cls, challenge, request):
        for campo, valor in (request.form or request.get_json()).items():
            setattr(challenge, campo, valor)
        db.session.commit()
        return challenge

    @classmethod
    def solve(cls, user, team, challenge, request):
        super().solve(user, team, challenge, request)
        liberar_ondas_para(user, team, liberar_registros)


def load(app):
    db.create_all()
    upgrade(plugin_name="hikari_challenge")
    CHALLENGE_CLASSES[DesafioHikari.id] = DesafioHikari
    register_plugin_assets_directory(app, base_path=PASTA_DO_TIPO)
