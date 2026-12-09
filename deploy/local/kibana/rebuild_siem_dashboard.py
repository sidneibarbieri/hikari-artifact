# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Recria o painel HIKARI SIEM no Kibana 8.19 pela API REST.

O painel orienta a investigação sem responder desafio: volume por fonte e
severidade no tempo. As duas buscas salvas, com as colunas certas para cada
formato de registro, ficam no Discover e fora do painel, porque as linhas mais
recentes do índice também respondiam desafios. Ele listava os IPs, processos, portas, URLs e tipos de
evento mais frequentes, e no cenário da Ciber Week Brisanet esses valores
eram flags. Uma das visualizações ainda estourava o limite de memória do
Elasticsearch a cada abertura.
"""

import json
import os
import urllib.request
from typing import Dict, List, Optional

KIBANA_BASE = os.environ.get("KIBANA_BASE", "http://localhost:5601/hikari/kibana")
INDEX_ID = "competition1"
DASHBOARD_ID = "hikari-siem"
PERIODO_DO_PAINEL = ("now-2y", "now+6M")
VERSION = "8.19.0"
# Parte dos registros do QRadar traz o nome da regra no lugar da fonte, e um
# desses nomes respondia um desafio. Só fontes com nome de identificador entram.
FONTE_IDENTIFICADOR = "[a-z][a-z0-9_]*"
INDEX_FIELDS = (
    ("@timestamp", "date"),
    ("source.ip", "ip"),
    ("destination.ip", "ip"),
    ("destination.port", "number"),
    ("event.severity_label", "string"),
    ("message", "string"),
    ("event.action", "string"),
    ("url.full", "string"),
    ("process.name", "string"),
)
# O cenário da Ciber Week foi escrito em horário de Brasília: as exportações de
# madrugada caem entre 0h e 5h de Brasília, e não de UTC. O mapa de horário usa
# o mesmo fuso, para que "fora do expediente" signifique o que o analista espera.
FUSO_DO_CENARIO = "America/Sao_Paulo"
DIAS_DA_SEMANA = ("1 seg", "2 ter", "3 qua", "4 qui", "5 sex", "6 sáb", "7 dom")
LISTA_DE_DIAS = ", ".join("'" + dia + "'" for dia in DIAS_DA_SEMANA)
CAMPOS_CALCULADOS = {
    # Texto com dois dígitos ("00" a "23"): o mapa de calor ordena as categorias
    # como texto, e um número puro sairia como 0, 1, 10, 11, ..., 2, 20.
    "hora_do_dia": {
        "type": "keyword",
        "script": {"source": (
            "if (doc['@timestamp'].size() == 0) { return; } "
            f"int hora = doc['@timestamp'].value.withZoneSameInstant(ZoneId.of('{FUSO_DO_CENARIO}')).getHour(); "
            "emit(hora < 10 ? '0' + hora : '' + hora);"
        )},
    },
    "dia_da_semana": {
        "type": "keyword",
        "script": {"source": (
            "if (doc['@timestamp'].size() == 0) { return; } "
            "String[] dias = new String[] {" + LISTA_DE_DIAS + "}; "
            f"emit(dias[doc['@timestamp'].value.withZoneSameInstant(ZoneId.of('{FUSO_DO_CENARIO}')).getDayOfWeekEnum().getValue() - 1]);"
        )},
    },
}
# Só estes resultados entram nos gráficos: em uma fonte o campo carrega a ação
# do produto de defesa, e esse valor respondia um desafio.
RESULTADOS_EXIBIDOS = "success|denied"
CORES_DE_RESULTADO = {"success": "#54B399", "denied": "#E7664C"}
CORES_DE_SEVERIDADE = {"Informativo": "#98A2B3", "Baixa": "#54B399", "Média": "#D6BF57",
                       "Alta": "#DA8B45", "Crítico": "#E7664C"}
# Fontes que não são atividade de usuário ou de host: um despejo gravado num só
# instante e um ataque volumétrico. No mapa de horário elas apagariam o resto.
FORA_DO_MAPA_DE_HORARIO = "NOT event.dataset:(credenciais OR ddos)"
REFERENCIA_DO_INDICE = {
    "type": "index-pattern",
    "name": "kibanaSavedObjectMeta.searchSourceJSON.index",
    "id": INDEX_ID,
}
ORIENTACAO = """**Como usar este painel.** Os gráficos mostram onde e quando há evidência, nunca a resposta.
No Discover, o botão Open traz duas buscas salvas com as colunas de cada formato: **Eventos no padrão ECS**, com
campos como `source.ip`, e **Eventos exportados do QRadar**, cujos campos têm espaço no nome e vão entre aspas, como
`"Source IP":"10.0.0.5"`."""


def requisitar(metodo: str, caminho: str, corpo: Optional[dict] = None) -> dict:
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    pedido = urllib.request.Request(f"{KIBANA_BASE}{caminho}", data=dados, method=metodo)
    pedido.add_header("Content-Type", "application/json")
    pedido.add_header("kbn-xsrf", "true")
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return json.loads(resposta.read() or b"{}")


def salvar(tipo: str, identificador: str, atributos: dict, referencias: List[dict]) -> None:
    requisitar(
        "POST",
        f"/api/saved_objects/{tipo}/{identificador}?overwrite=true",
        {"attributes": atributos, "references": referencias},
    )
    print(f"  {tipo}/{identificador}: OK")


def busca_do_indice(kql: str = "") -> str:
    return json.dumps({
        "query": {"language": "kuery", "query": kql},
        "filter": [],
        "indexRefName": REFERENCIA_DO_INDICE["name"],
    })


def criar_padrao_de_indice() -> None:
    tipo_no_elasticsearch = {"date": "date", "ip": "ip", "number": "long", "string": "keyword"}
    campos = [
        {"name": nome, "type": tipo, "esTypes": [tipo_no_elasticsearch[tipo]]}
        for nome, tipo in INDEX_FIELDS
    ]
    salvar(
        "index-pattern",
        INDEX_ID,
        {"title": INDEX_ID, "timeFieldName": "@timestamp", "fields": json.dumps(campos),
         "runtimeFieldMap": json.dumps(CAMPOS_CALCULADOS)},
        [],
    )


def salvar_visualizacao(identificador: str, titulo: str, tipo: str, parametros: dict,
                        agregacoes: List[dict], kql: str = "", cores: Optional[Dict[str, str]] = None) -> None:
    estado = {"title": titulo, "type": tipo, "params": parametros, "aggs": agregacoes}
    atributos = {
        "title": titulo,
        "visState": json.dumps(estado),
        "uiStateJSON": json.dumps({"vis": {"colors": cores}} if cores else {}),
        "version": 1,
        "kibanaSavedObjectMeta": {"searchSourceJSON": busca_do_indice(kql)},
    }
    salvar("visualization", identificador, atributos, [REFERENCIA_DO_INDICE])


def contagem() -> dict:
    return {"id": "1", "enabled": True, "type": "count", "schema": "metric", "params": {"customLabel": "Eventos"}}


def por_fonte(identificador: str, schema: str, tamanho: int) -> dict:
    return {
        "id": identificador, "enabled": True, "type": "terms", "schema": schema,
        "params": {
            "field": "event.dataset.keyword",
            "size": tamanho,
            "order": "desc",
            "orderBy": "1",
            "include": FONTE_IDENTIFICADOR,
            "customLabel": "Fonte",
        },
    }


def no_tempo() -> dict:
    return {
        "id": "2", "enabled": True, "type": "date_histogram", "schema": "segment",
        "params": {"field": "@timestamp", "interval": "auto", "min_doc_count": 1, "extended_bounds": {}},
    }


def barras_empilhadas(rotulo_do_eixo: str) -> dict:
    return {
        "type": "histogram",
        "grid": {"categoryLines": False},
        "categoryAxes": [{
            "id": "CategoryAxis-1", "type": "category", "position": "bottom", "show": True,
            "style": {}, "scale": {"type": "linear"}, "labels": {"show": True, "truncate": 100}, "title": {},
        }],
        "valueAxes": [{
            "id": "ValueAxis-1", "name": "LeftAxis-1", "type": "value", "position": "left", "show": True,
            "style": {}, "scale": {"type": "linear", "mode": "normal"},
            "labels": {"show": True, "rotate": 0, "filter": False, "truncate": 100},
            "title": {"text": rotulo_do_eixo},
        }],
        "seriesParams": [{
            "show": True, "type": "histogram", "mode": "stacked",
            "data": {"label": "Eventos", "id": "1"}, "valueAxis": "ValueAxis-1",
        }],
        "addTooltip": True,
        "addLegend": True,
        "legendPosition": "right",
        "times": [],
        "addTimeMarker": False,
    }


def criar_orientacao() -> None:
    estado = {
        "title": "Como usar este painel",
        "type": "markdown",
        "params": {"markdown": ORIENTACAO, "fontSize": 11, "openLinksInNewTab": False},
        "aggs": [],
    }
    atributos = {
        "title": "Como usar este painel",
        "visState": json.dumps(estado),
        "uiStateJSON": "{}",
        "version": 1,
        "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps({"query": {"language": "kuery", "query": ""}, "filter": []})},
    }
    salvar("visualization", "siem-orientacao", atributos, [])


def criar_fontes_no_tempo() -> None:
    salvar_visualizacao(
        "siem-fontes-no-tempo", "Eventos por fonte ao longo do tempo", "histogram",
        barras_empilhadas("Eventos"), [contagem(), no_tempo(), por_fonte("3", "group", 12)],
    )


def criar_tabela_de_fontes() -> None:
    parametros = {"perPage": 12, "showPartialRows": False, "showMetricsAtAllLevels": False, "showTotal": True, "totalFunc": "sum"}
    salvar_visualizacao(
        "siem-tabela-de-fontes", "Eventos por fonte", "table",
        parametros, [contagem(), por_fonte("2", "bucket", 40)],
    )


def criar_severidade_no_tempo() -> None:
    severidade = {
        "id": "3", "enabled": True, "type": "terms", "schema": "group",
        "params": {"field": "event.severity_label.keyword", "size": 5, "order": "desc", "orderBy": "1", "customLabel": "Severidade"},
    }
    salvar_visualizacao(
        "siem-severidade-no-tempo", "Severidade ao longo do tempo", "histogram",
        barras_empilhadas("Eventos"), [contagem(), no_tempo(), severidade], cores=CORES_DE_SEVERIDADE,
    )


def por_termo(identificador: str, schema: str, campo: str, tamanho: int, rotulo: str,
              incluir: str = "", por_chave: bool = False) -> dict:
    parametros = {"field": campo, "size": tamanho, "customLabel": rotulo,
                  "order": "asc" if por_chave else "desc", "orderBy": "_key" if por_chave else "1"}
    if incluir:
        parametros["include"] = incluir
    return {"id": identificador, "enabled": True, "type": "terms", "schema": schema, "params": parametros}


def criar_indicador(identificador: str, titulo: str, rotulo: str, kql: str = "") -> None:
    parametros = {
        "addTooltip": True, "addLegend": False, "type": "metric",
        "metric": {
            "percentageMode": False, "useRanges": False, "colorSchema": "Green to Red",
            "metricColorMode": "None", "colorsRange": [{"from": 0, "to": 10000}],
            "labels": {"show": True}, "invertColors": False,
            "style": {"bgFill": "#000", "bgColor": False, "labelColor": False, "subText": "", "fontSize": 34},
        },
    }
    contador = {"id": "1", "enabled": True, "type": "count", "schema": "metric", "params": {"customLabel": rotulo}}
    salvar_visualizacao(identificador, titulo, "metric", parametros, [contador], kql)


def criar_indicadores() -> None:
    criar_indicador("siem-indicador-eventos", "Eventos", "eventos no período")
    criar_indicador("siem-indicador-severidade", "Severidade alta ou crítica", "eventos prioritários",
                    'event.severity_label:("Alta" OR "Crítico")')
    criar_indicador("siem-indicador-falhas", "Eventos negados", "eventos negados",
                    "event.outcome:denied")


def criar_mapa_de_horario() -> None:
    parametros = {
        "type": "heatmap", "addTooltip": True, "addLegend": True, "enableHover": False,
        "legendPosition": "right", "times": [], "colorsNumber": 6, "colorSchema": "Greens",
        # Escala invertida: no tema escuro, mais atividade aparece mais clara.
        "setColorRange": False, "colorsRange": [], "invertColors": True, "percentageMode": False,
        "valueAxes": [{"show": False, "id": "ValueAxis-1", "type": "value",
                       "scale": {"type": "linear", "defaultYExtents": False},
                       "labels": {"show": False, "rotate": 0, "overwriteColor": False, "color": "black"}}],
    }
    salvar_visualizacao(
        "siem-mapa-de-horario", "Atividade de usuários e hosts por hora (horário de Brasília)", "heatmap",
        parametros,
        [contagem(),
         por_termo("2", "segment", "hora_do_dia", 24, "Hora", por_chave=True),
         por_termo("3", "group", "dia_da_semana", 7, "Dia", por_chave=True)],
        FORA_DO_MAPA_DE_HORARIO,
    )


def criar_negados_no_tempo() -> None:
    salvar_visualizacao(
        "siem-autenticacao-no-tempo", "Eventos negados ao longo do tempo", "histogram",
        barras_empilhadas("Eventos"), [contagem(), no_tempo()],
        "event.outcome:denied",
    )


def criar_resultado_por_fonte() -> None:
    parametros = barras_empilhadas("Eventos")
    parametros["type"] = "horizontal_bar"
    salvar_visualizacao(
        "siem-resultado-por-fonte", "Aprovados e negados por fonte", "horizontal_bar",
        parametros,
        [contagem(),
         por_fonte("2", "segment", 15),
         por_termo("3", "group", "event.outcome.keyword", 2, "Resultado", incluir=RESULTADOS_EXIBIDOS)],
        "event.outcome:(success OR denied)", cores=CORES_DE_RESULTADO,
    )


def criar_busca(identificador: str, titulo: str, descricao: str, kql: str, colunas: List[str]) -> None:
    atributos = {
        "title": titulo,
        "description": descricao,
        "columns": colunas,
        "sort": [["@timestamp", "desc"]],
        "kibanaSavedObjectMeta": {"searchSourceJSON": busca_do_indice(kql)},
    }
    salvar("search", identificador, atributos, [REFERENCIA_DO_INDICE])


def criar_buscas() -> None:
    criar_busca(
        "siem-eventos-ecs", "Eventos no padrão ECS",
        "Registros com campos pontuados, como source.ip e user.name.",
        # Os casos com nome de regra no lugar da fonte também têm event.action;
        # quase nenhum tem event.outcome.
        "event.outcome:*",
        ["event.dataset", "source.ip", "destination.ip", "destination.port", "user.name", "host.name", "event.action", "event.outcome"],
    )
    criar_busca(
        "siem-eventos-qradar", "Eventos exportados do QRadar",
        "Registros com colunas do QRadar, que têm espaço no nome.",
        '"Event Name":*',
        ["event.dataset", "Source IP", "Destination IP", "Destination Port", "Username", "Event Name", "Low Level Category"],
    )


BUSCAS_SALVAS = ("siem-eventos-ecs", "siem-eventos-qradar")

# Identificador, tipo, x, y, largura, altura numa grade de 48 colunas.
PAINEIS = (
    ("siem-orientacao", "visualization", 0, 0, 48, 4),
    ("siem-indicador-eventos", "visualization", 0, 4, 16, 7),
    ("siem-indicador-severidade", "visualization", 16, 4, 16, 7),
    ("siem-indicador-falhas", "visualization", 32, 4, 16, 7),
    ("siem-fontes-no-tempo", "visualization", 0, 11, 32, 15),
    ("siem-tabela-de-fontes", "visualization", 32, 11, 16, 15),
    ("siem-mapa-de-horario", "visualization", 0, 26, 24, 15),
    ("siem-autenticacao-no-tempo", "visualization", 24, 26, 24, 15),
    ("siem-severidade-no-tempo", "visualization", 0, 41, 24, 14),
    ("siem-resultado-por-fonte", "visualization", 24, 41, 24, 14),
)


def criar_painel() -> None:
    paineis, referencias = [], []
    for posicao, (identificador, tipo, x, y, largura, altura) in enumerate(PAINEIS):
        nome = f"painel_{posicao}"
        paineis.append({
            "panelIndex": nome,
            "gridData": {"x": x, "y": y, "w": largura, "h": altura, "i": nome},
            "type": tipo,
            "embeddableConfig": {},
            "panelRefName": nome,
            "version": VERSION,
        })
        referencias.append({"type": tipo, "name": nome, "id": identificador})
    atributos = {
        "title": "HIKARI SIEM",
        "description": "Onde e quando há evidência, e as listas de eventos de cada formato de registro.",
        "panelsJSON": json.dumps(paineis),
        "optionsJSON": json.dumps({"useMargins": True, "syncColors": False, "hidePanelTitles": False}),
        "version": 1,
        "timeRestore": True,
        "timeFrom": PERIODO_DO_PAINEL[0],
        "timeTo": PERIODO_DO_PAINEL[1],
        "refreshInterval": {"pause": True, "value": 0},
        "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps({"query": {"language": "kuery", "query": ""}, "filter": []})},
    }
    salvar("dashboard", DASHBOARD_ID, atributos, referencias)


def objetos_do_siem(tipo: str) -> List[Dict[str, str]]:
    achados = requisitar("GET", f"/api/saved_objects/_find?type={tipo}&per_page=500&fields=title")
    return [objeto for objeto in achados["saved_objects"] if objeto["id"].startswith("siem-")]


def remover_objetos_antigos() -> None:
    """Apaga as visualizações e buscas do painel anterior, que expunham respostas."""
    atuais = {identificador for identificador, *_ in PAINEIS} | set(BUSCAS_SALVAS)
    for tipo in ("visualization", "search"):
        for objeto in objetos_do_siem(tipo):
            if objeto["id"] not in atuais:
                requisitar("DELETE", f"/api/saved_objects/{tipo}/{objeto['id']}?force=true")
                print(f"  removido {tipo}/{objeto['id']}")


def main() -> None:
    print("Recriando o painel HIKARI SIEM pela API do Kibana...")
    criar_padrao_de_indice()
    criar_orientacao()
    criar_fontes_no_tempo()
    criar_tabela_de_fontes()
    criar_severidade_no_tempo()
    criar_indicadores()
    criar_mapa_de_horario()
    criar_negados_no_tempo()
    criar_resultado_por_fonte()
    criar_buscas()
    criar_painel()
    remover_objetos_antigos()
    print("Painel recriado.")


if __name__ == "__main__":
    main()
