# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Ver LICENSE.
"""WTForms binding for the feedback questionnaire.

The form is flat by design — every field is rendered in the template by
walking ``FIELD_GROUPS`` so the visual grouping lives next to the
instrument it implements, not in the storage layer. Optional fields keep
``validators`` minimal; the Pydantic DTO is the authoritative gate.
"""

from typing import Iterable, List, Tuple

from flask_wtf import FlaskForm
from wtforms import HiddenField, SelectField, SelectMultipleField, SubmitField, TextAreaField, widgets
from wtforms.validators import DataRequired, Optional as OptionalValidator

from CTFd.forms import CTFdCSRF


YEARS_BANDS = [
    ("", "—"),
    ("none", "Sem experiência prévia"),
    ("lt_1", "Menos de 1 ano"),
    ("1_2", "1 a 2 anos"),
    ("3_5", "3 a 5 anos"),
    ("6_10", "6 a 10 anos"),
    ("gt_10", "Mais de 10 anos"),
]

PRIMARY_ROLES = [
    ("", "—"),
    ("student", "Estudante"),
    ("soc_analyst_t1", "Analista SOC, nível 1"),
    ("soc_analyst_t2", "Analista SOC, nível 2 ou superior"),
    ("incident_responder", "Analista de resposta a incidentes"),
    ("threat_hunter", "Caçador de ameaças (threat hunter)"),
    ("forensics_analyst", "Analista forense"),
    ("educator", "Educador ou instrutor"),
    ("researcher", "Pesquisador"),
    ("other", "Outro"),
]

PRIOR_CTF_BANDS = [
    ("", "—"),
    ("0", "Nenhum"),
    ("1_3", "1 a 3 eventos"),
    ("4_10", "4 a 10 eventos"),
    ("gt_10", "Mais de 10 eventos"),
]

FORMAL_EDUCATION = [
    ("", "—"),
    ("none", "Sem formação formal em computação ou segurança"),
    ("on_the_job", "Aprendizado prático predominante"),
    ("vendor_certification", "Certificação profissional em tecnologia ou segurança"),
    ("undergraduate_computing", "Graduação em computação ou área próxima"),
    ("undergraduate_cyber", "Graduação com foco em segurança cibernética"),
    ("postgraduate_computing", "Pós-graduação em computação ou área próxima"),
    ("postgraduate_cyber", "Pós-graduação com foco em segurança cibernética"),
    ("other", "Outra formação relevante"),
]

MITRE_TACTICS = [
    ("reconnaissance", "Reconhecimento"),
    ("resource_development", "Preparação de recursos para o ataque"),
    ("initial_access", "Acesso inicial"),
    ("execution", "Execução"),
    ("persistence", "Persistência"),
    ("privilege_escalation", "Escalação de privilégios"),
    ("defense_evasion", "Evasão de defesa"),
    ("credential_access", "Acesso a credenciais"),
    ("discovery", "Descoberta"),
    ("lateral_movement", "Movimento lateral"),
    ("collection", "Coleta"),
    ("command_and_control", "Comando e controle"),
    ("exfiltration", "Exfiltração"),
    ("impact", "Impacto"),
]


class _MultiCheckbox(SelectMultipleField):
    widget = widgets.ListWidget(prefix_label=False)
    option_widget = widgets.CheckboxInput()


def _score_choices(start: int, end: int, baixo: str = "", alto: str = ""):
    """Opções numéricas com o significado dos extremos escrito na própria opção.

    A legenda da escala fica no cabeçalho do grupo, mas quem responde rola a
    página e a perde de vista. Repetir o sentido no primeiro e no último item
    dispensa memória, e é o que separa uma escala respondida com atenção de uma
    escala respondida no chute.
    """
    opcoes = [("", "— Selecione —")]
    for valor in range(start, end + 1):
        rotulo = str(valor)
        if valor == start and baixo:
            rotulo = f"{valor} — {baixo}"
        elif valor == end and alto:
            rotulo = f"{valor} — {alto}"
        opcoes.append((str(valor), rotulo))
    return opcoes


def _score5(label, baixo="", alto=""):
    return SelectField(
        label,
        choices=_score_choices(1, 5, baixo, alto),
        validators=[OptionalValidator()],
    )


def _score7(label, baixo="", alto=""):
    return SelectField(
        label,
        choices=_score_choices(1, 7, baixo, alto),
        validators=[OptionalValidator()],
    )


def _score10(label, baixo="", alto=""):
    return SelectField(
        label,
        choices=_score_choices(0, 10, baixo, alto),
        validators=[OptionalValidator()],
    )


def _optional_select(label, choices):
    return SelectField(label, choices=choices, validators=[OptionalValidator()])


class FeedbackForm(FlaskForm):
    class Meta:
        csrf = True
        csrf_class = CTFdCSRF
        csrf_field_name = "nonce"

    phase = HiddenField(default="post", validators=[DataRequired()])

    years_cyber_experience = _optional_select("Tempo de experiência em segurança cibernética", YEARS_BANDS)
    primary_role = _optional_select("Função principal", PRIMARY_ROLES)
    prior_ctf_count = _optional_select("Participações anteriores em CTF", PRIOR_CTF_BANDS)
    years_soc_experience = _optional_select("Tempo em SOC ou função equivalente", YEARS_BANDS)
    formal_education = _optional_select("Maior formação concluída ou em andamento", FORMAL_EDUCATION)

    self_cyber_defense_analyst = _score5("Investigar alertas, logs e evidências de defesa cibernética", baixo="não consigo fazer", alto="consigo fazer sozinho")
    self_incident_responder = _score5("Conduzir resposta técnica a incidentes", baixo="não consigo fazer", alto="consigo fazer sozinho")
    self_threat_warning_analyst = _score5("Interpretar indícios de ameaça e priorizar alertas", baixo="não consigo fazer", alto="consigo fazer sozinho")
    self_forensics_analyst = _score5("Analisar evidências forenses de sistemas e redes", baixo="não consigo fazer", alto="consigo fazer sozinho")
    self_vuln_assessment_analyst = _score5("Avaliar vulnerabilidades e impacto operacional", baixo="não consigo fazer", alto="consigo fazer sozinho")

    tool_kibana = _score5("Kibana / Elastic", baixo="nunca usei", alto="consigo ensinar")
    tool_kql = _score5("Escrita de consultas KQL", baixo="nunca usei", alto="consigo ensinar")
    tool_attack_framework = _score5("Reconhecimento de etapas de uma cadeia de ataque", baixo="nunca usei", alto="consigo ensinar")
    tool_other_siem = _score5("Uso de outro SIEM, como Splunk ou Sentinel", baixo="nunca usei", alto="consigo ensinar")

    mitre_tactics_practised = _MultiCheckbox(
        "Etapas da cadeia de ataque investigadas durante a competição",
        choices=MITRE_TACTICS,
        validators=[OptionalValidator()],
    )

    # As âncoras agora aparecem na própria opção, então o rótulo dispensa a
    # legenda entre parênteses que o competidor teria de reler a cada item.
    tlx_mental_demand = _score7(
        "Esforço mental exigido pelos desafios",
        baixo="esforço baixo", alto="esforço alto")
    tlx_temporal_demand = _score7(
        "Pressão de tempo durante a competição",
        baixo="pressão baixa", alto="pressão alta")
    tlx_performance = _score7(
        "Quanto você conseguiu fazer do que pretendia nos desafios",
        baixo="consegui muito pouco", alto="consegui tudo")
    tlx_effort = _score7(
        "Esforço geral para concluir os desafios",
        baixo="esforço baixo", alto="esforço alto")
    tlx_frustration = _score7(
        "Frustração sentida durante a competição",
        baixo="nenhuma frustração", alto="muita frustração")

    sus_would_use_frequently = _score5("Eu usaria o Hikari em outros treinamentos", baixo="discordo totalmente", alto="concordo totalmente")
    sus_unnecessarily_complex = _score5("Achei o Hikari mais complexo do que precisava ser", baixo="discordo totalmente", alto="concordo totalmente")
    sus_easy_to_use = _score5("Achei o Hikari fácil de usar", baixo="discordo totalmente", alto="concordo totalmente")
    sus_needed_support = _score5("Eu precisaria de suporte técnico para usar o Hikari", baixo="discordo totalmente", alto="concordo totalmente")
    sus_functions_well_integrated = _score5("As partes do Hikari funcionam de forma integrada", baixo="discordo totalmente", alto="concordo totalmente")
    sus_too_much_inconsistency = _score5("Percebi inconsistências na experiência de uso", baixo="discordo totalmente", alto="concordo totalmente")
    sus_quick_to_learn = _score5("A maioria das pessoas aprenderia a usar o Hikari rapidamente", baixo="discordo totalmente", alto="concordo totalmente")
    sus_cumbersome = _score5("Achei o Hikari trabalhoso de usar", baixo="discordo totalmente", alto="concordo totalmente")
    sus_felt_confident = _score5("Senti confiança ao usar o Hikari", baixo="discordo totalmente", alto="concordo totalmente")
    sus_needed_to_learn_a_lot = _score5("Precisei aprender muitas coisas antes de conseguir usar o Hikari", baixo="discordo totalmente", alto="concordo totalmente")

    learning_log_analysis = _score5("Análise de logs", baixo="não melhorei", alto="melhorei muito")
    learning_pattern_correlation = _score5("Correlação entre fontes de dados", baixo="não melhorei", alto="melhorei muito")
    learning_hypothesis_generation = _score5("Geração de hipóteses", baixo="não melhorei", alto="melhorei muito")
    learning_tool_fluency = _score5("Uso do Kibana e da linguagem KQL", baixo="não melhorei", alto="melhorei muito")
    learning_time_to_detect = _score5("Rapidez para detectar um ataque", baixo="não melhorei", alto="melhorei muito")
    learning_documentation = _score5("Registro do que foi investigado", baixo="não melhorei", alto="melhorei muito")

    realism_attack_chain = _score5("Realismo da cadeia de ataque", baixo="pouco parecido", alto="muito parecido")
    realism_telemetry = _score5("Realismo dos logs e eventos disponíveis no SIEM", baixo="pouco parecido", alto="muito parecido")
    realism_pace = _score5("Realismo do ritmo e da pressão", baixo="pouco parecido", alto="muito parecido")

    nps_recommend = _score10(
        "Qual é a probabilidade de recomendar o Hikari em treinamentos de defesa cibernética?",
        baixo="não recomendaria", alto="recomendaria com certeza")

    most_valuable_technique = TextAreaField(
        "Qual técnica ou procedimento mais contribuiu para resolver os desafios? Cite um exemplo.",
        validators=[OptionalValidator()],
    )
    biggest_learning_blocker = TextAreaField(
        "Qual foi o principal obstáculo durante a competição e como ele poderia ser reduzido?",
        validators=[OptionalValidator()],
    )
    other_comments = TextAreaField(
        "Quer contar mais alguma coisa? (opcional)",
        validators=[OptionalValidator()],
    )

    submit = SubmitField("Enviar respostas")


# Visual grouping for the template. Each tuple is (section_id, title,
# description, list of field names). The template walks this and renders
# matching form fields in order.
FIELD_GROUPS: Tuple[Tuple[str, str, str, Tuple[str, ...]], ...] = (
    (
        "background",
        "Perfil e exposição prévia",
        "Conte sua experiência anterior. Isso ajuda a comparar respostas de pessoas com trajetórias diferentes.",
        (
            "years_cyber_experience",
            "primary_role",
            "prior_ctf_count",
            "years_soc_experience",
            "formal_education",
        ),
    ),
    (
        "nice_self",
        "Autoavaliação de competência",
        "Avalie o quanto você consegue fazer cada tarefa. Escala: 1 = não consigo fazer; 5 = consigo fazer sozinho.",
        (
            "self_cyber_defense_analyst",
            "self_incident_responder",
            "self_threat_warning_analyst",
            "self_forensics_analyst",
            "self_vuln_assessment_analyst",
        ),
    ),
    (
        "tool_fluency",
        "Fluência em ferramentas",
        "Diga o quanto você conhece cada ferramenta. Escala: 1 = nunca usei; 5 = consigo ensinar outra pessoa.",
        (
            "tool_kibana",
            "tool_kql",
            "tool_attack_framework",
            "tool_other_siem",
        ),
    ),
    (
        "tactics",
        "Táticas de ataque praticadas",
        "Marque as etapas que você reconheceu ou investigou durante a competição.",
        ("mitre_tactics_practised",),
    ),
    (
        "tlx",
        "Carga de trabalho percebida",
        "Responda sobre o esforço que a competição exigiu de você. Cada item mostra o que significam o 1 e o 7.",
        (
            "tlx_mental_demand",
            "tlx_temporal_demand",
            "tlx_performance",
            "tlx_effort",
            "tlx_frustration",
        ),
    ),
    (
        "sus",
        "Usabilidade percebida",
        "Responda sobre a experiência de uso do Hikari. Escala: 1 = discordo totalmente; 5 = concordo totalmente.",
        (
            "sus_would_use_frequently",
            "sus_unnecessarily_complex",
            "sus_easy_to_use",
            "sus_needed_support",
            "sus_functions_well_integrated",
            "sus_too_much_inconsistency",
            "sus_quick_to_learn",
            "sus_cumbersome",
            "sus_felt_confident",
            "sus_needed_to_learn_a_lot",
        ),
    ),
    (
        "learning",
        "Melhoria percebida de habilidades",
        "Compare o quanto você sabia antes e depois da competição. Escala: 1 = não melhorei; 5 = melhorei muito.",
        (
            "learning_log_analysis",
            "learning_pattern_correlation",
            "learning_hypothesis_generation",
            "learning_tool_fluency",
            "learning_time_to_detect",
            "learning_documentation",
        ),
    ),
    (
        "realism",
        "Realismo",
        "Avalie o quanto o exercício se parece com o trabalho real. Escala: 1 = pouco parecido; 5 = muito parecido.",
        (
            "realism_attack_chain",
            "realism_telemetry",
            "realism_pace",
        ),
    ),
    (
        "advocacy",
        "Recomendação",
        "Use 0 se você não recomendaria e 10 se recomendaria com certeza.",
        ("nps_recommend",),
    ),
    (
        "reflections",
        "Observações opcionais",
        "Registre apenas fatos ou exemplos que as escalas anteriores não capturam.",
        (
            "most_valuable_technique",
            "biggest_learning_blocker",
        ),
    ),
)


def iter_groups(form: FeedbackForm) -> Iterable[Tuple[str, str, str, List]]:
    for section_id, title, description, names in FIELD_GROUPS:
        fields = [getattr(form, name) for name in names]
        yield section_id, title, description, fields
