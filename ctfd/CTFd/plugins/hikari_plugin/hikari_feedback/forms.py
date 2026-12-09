# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""WTForms binding for the feedback questionnaire.

The form is flat by design — every field is rendered in the template by
walking ``FIELD_GROUPS`` so the visual grouping lives next to the
instrument it implements, not in the storage layer. Optional fields keep
``validators`` minimal; the Pydantic DTO is the authoritative gate.
"""

from typing import Iterable, List, Tuple

from flask_babel import lazy_gettext
from flask_wtf import FlaskForm
from wtforms import HiddenField, SelectField, SelectMultipleField, SubmitField, TextAreaField, widgets
from wtforms.validators import DataRequired, Optional as OptionalValidator

from CTFd.forms import CTFdCSRF


YEARS_BANDS = [
    ("", "—"),
    ("none", lazy_gettext("No prior experience")),
    ("lt_1", lazy_gettext("Less than 1 year")),
    ("1_2", lazy_gettext("1 to 2 years")),
    ("3_5", lazy_gettext("3 to 5 years")),
    ("6_10", lazy_gettext("6 to 10 years")),
    ("gt_10", lazy_gettext("More than 10 years")),
]

PRIMARY_ROLES = [
    ("", "—"),
    ("student", lazy_gettext("Student")),
    ("soc_analyst_t1", lazy_gettext("SOC analyst, tier 1")),
    ("soc_analyst_t2", lazy_gettext("SOC analyst, tier 2 or above")),
    ("incident_responder", lazy_gettext("Incident response analyst")),
    ("threat_hunter", lazy_gettext("Threat hunting analyst")),
    ("forensics_analyst", lazy_gettext("Forensics analyst")),
    ("educator", lazy_gettext("Educator or instructor")),
    ("researcher", lazy_gettext("Researcher")),
    ("other", lazy_gettext("Other")),
]

PRIOR_CTF_BANDS = [
    ("", "—"),
    ("0", lazy_gettext("None")),
    ("1_3", lazy_gettext("1 to 3 events")),
    ("4_10", lazy_gettext("4 to 10 events")),
    ("gt_10", lazy_gettext("More than 10 events")),
]

FORMAL_EDUCATION = [
    ("", "—"),
    ("none", lazy_gettext("No formal education in computing or security")),
    ("on_the_job", lazy_gettext("Mostly hands-on learning")),
    ("vendor_certification", lazy_gettext("Professional certification in technology or security")),
    ("undergraduate_computing", lazy_gettext("Bachelor's degree in computing or a related field")),
    ("undergraduate_cyber", lazy_gettext("Bachelor's degree focused on cybersecurity")),
    ("postgraduate_computing", lazy_gettext("Graduate degree in computing or a related field")),
    ("postgraduate_cyber", lazy_gettext("Graduate degree focused on cybersecurity")),
    ("other", lazy_gettext("Other relevant education")),
]

MITRE_TACTICS = [
    ("reconnaissance", lazy_gettext("Reconnaissance")),
    ("resource_development", lazy_gettext("Resource development")),
    ("initial_access", lazy_gettext("Initial access")),
    ("execution", lazy_gettext("Execution")),
    ("persistence", lazy_gettext("Persistence")),
    ("privilege_escalation", lazy_gettext("Privilege escalation")),
    ("defense_evasion", lazy_gettext("Defense evasion")),
    ("credential_access", lazy_gettext("Credential access")),
    ("discovery", lazy_gettext("Discovery")),
    ("lateral_movement", lazy_gettext("Lateral movement")),
    ("collection", lazy_gettext("Collection")),
    ("command_and_control", lazy_gettext("Command and control")),
    ("exfiltration", lazy_gettext("Exfiltration")),
    ("impact", lazy_gettext("Impact")),
]


class _MultiCheckbox(SelectMultipleField):
    widget = widgets.ListWidget(prefix_label=False)
    option_widget = widgets.CheckboxInput()


def _score_choices(start: int, end: int, baixo=None, alto=None):
    """Opções numéricas com o significado dos extremos escrito na própria opção.

    A legenda da escala fica no cabeçalho do grupo, mas quem responde rola a
    página e a perde de vista. Repetir o sentido no primeiro e no último item
    dispensa memória, e é o que separa uma escala respondida com atenção de uma
    escala respondida no chute.
    """
    opcoes = [("", lazy_gettext("— Select —"))]
    for valor in range(start, end + 1):
        rotulo = str(valor)
        if valor == start and baixo is not None:
            rotulo = lazy_gettext("%(valor)s — %(ancora)s", valor=valor, ancora=baixo)
        elif valor == end and alto is not None:
            rotulo = lazy_gettext("%(valor)s — %(ancora)s", valor=valor, ancora=alto)
        opcoes.append((str(valor), rotulo))
    return opcoes


def _score5(label, baixo=None, alto=None):
    return SelectField(
        label,
        choices=_score_choices(1, 5, baixo, alto),
        validators=[OptionalValidator()],
    )


def _score7(label, baixo=None, alto=None):
    return SelectField(
        label,
        choices=_score_choices(1, 7, baixo, alto),
        validators=[OptionalValidator()],
    )


def _score10(label, baixo=None, alto=None):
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

    years_cyber_experience = _optional_select(
        lazy_gettext("Time of experience in cybersecurity"),
        YEARS_BANDS)
    primary_role = _optional_select(lazy_gettext("Main role"), PRIMARY_ROLES)
    prior_ctf_count = _optional_select(lazy_gettext("Previous CTF participations"), PRIOR_CTF_BANDS)
    years_soc_experience = _optional_select(
        lazy_gettext("Time in a SOC or equivalent role"),
        YEARS_BANDS)
    formal_education = _optional_select(
        lazy_gettext("Highest education completed or in progress"),
        FORMAL_EDUCATION)

    self_cyber_defense_analyst = _score5(
        lazy_gettext("Investigate alerts, logs and cyber defense evidence"),
        baixo=lazy_gettext("I cannot do it"), alto=lazy_gettext("I can do it on my own"))
    self_incident_responder = _score5(
        lazy_gettext("Lead the technical response to incidents"),
        baixo=lazy_gettext("I cannot do it"), alto=lazy_gettext("I can do it on my own"))
    self_threat_warning_analyst = _score5(
        lazy_gettext("Interpret threat indicators and prioritize alerts"),
        baixo=lazy_gettext("I cannot do it"), alto=lazy_gettext("I can do it on my own"))
    self_forensics_analyst = _score5(
        lazy_gettext("Analyze forensic evidence from systems and networks"),
        baixo=lazy_gettext("I cannot do it"), alto=lazy_gettext("I can do it on my own"))
    self_vuln_assessment_analyst = _score5(
        lazy_gettext("Assess vulnerabilities and operational impact"),
        baixo=lazy_gettext("I cannot do it"), alto=lazy_gettext("I can do it on my own"))

    tool_kibana = _score5(
        lazy_gettext("Kibana / Elastic"),
        baixo=lazy_gettext("never used it"), alto=lazy_gettext("I can teach it"))
    tool_kql = _score5(
        lazy_gettext("Writing KQL queries"),
        baixo=lazy_gettext("never used it"), alto=lazy_gettext("I can teach it"))
    tool_attack_framework = _score5(
        lazy_gettext("Recognizing the stages of an attack chain"),
        baixo=lazy_gettext("never used it"), alto=lazy_gettext("I can teach it"))
    tool_other_siem = _score5(
        lazy_gettext("Using another SIEM, such as Splunk or Sentinel"),
        baixo=lazy_gettext("never used it"), alto=lazy_gettext("I can teach it"))

    mitre_tactics_practised = _MultiCheckbox(
        lazy_gettext("Attack chain stages investigated during the competition"),
        choices=MITRE_TACTICS,
        validators=[OptionalValidator()],
    )

    # As âncoras agora aparecem na própria opção, então o rótulo dispensa a
    # legenda entre parênteses que o competidor teria de reler a cada item.
    tlx_mental_demand = _score7(
        lazy_gettext("Mental effort the challenges required"),
        baixo=lazy_gettext("low effort"), alto=lazy_gettext("high effort"))
    tlx_temporal_demand = _score7(
        lazy_gettext("Time pressure during the competition"),
        baixo=lazy_gettext("low pressure"), alto=lazy_gettext("high pressure"))
    tlx_performance = _score7(
        lazy_gettext("How much of what you intended in the challenges you managed to do"),
        baixo=lazy_gettext("very little"), alto=lazy_gettext("all of it"))
    tlx_effort = _score7(
        lazy_gettext("Overall effort to complete the challenges"),
        baixo=lazy_gettext("low effort"), alto=lazy_gettext("high effort"))
    tlx_frustration = _score7(
        lazy_gettext("Frustration felt during the competition"),
        baixo=lazy_gettext("no frustration"), alto=lazy_gettext("a lot of frustration"))

    sus_would_use_frequently = _score5(
        lazy_gettext("I would use Hikari in other trainings"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))
    sus_unnecessarily_complex = _score5(
        lazy_gettext("I found Hikari more complex than it needed to be"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))
    sus_easy_to_use = _score5(
        lazy_gettext("I found Hikari easy to use"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))
    sus_needed_support = _score5(
        lazy_gettext("I would need technical support to use Hikari"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))
    sus_functions_well_integrated = _score5(
        lazy_gettext("The parts of Hikari work together well"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))
    sus_too_much_inconsistency = _score5(
        lazy_gettext("I noticed inconsistencies in the experience of using it"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))
    sus_quick_to_learn = _score5(
        lazy_gettext("Most people would learn to use Hikari quickly"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))
    sus_cumbersome = _score5(
        lazy_gettext("I found Hikari cumbersome to use"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))
    sus_felt_confident = _score5(
        lazy_gettext("I felt confident using Hikari"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))
    sus_needed_to_learn_a_lot = _score5(
        lazy_gettext("I needed to learn a lot of things before I could use Hikari"),
        baixo=lazy_gettext("strongly disagree"), alto=lazy_gettext("strongly agree"))

    learning_log_analysis = _score5(
        lazy_gettext("Log analysis"),
        baixo=lazy_gettext("did not improve"), alto=lazy_gettext("improved a lot"))
    learning_pattern_correlation = _score5(
        lazy_gettext("Correlation across data sources"),
        baixo=lazy_gettext("did not improve"), alto=lazy_gettext("improved a lot"))
    learning_hypothesis_generation = _score5(
        lazy_gettext("Hypothesis generation"),
        baixo=lazy_gettext("did not improve"), alto=lazy_gettext("improved a lot"))
    learning_tool_fluency = _score5(
        lazy_gettext("Using Kibana and the KQL language"),
        baixo=lazy_gettext("did not improve"), alto=lazy_gettext("improved a lot"))
    learning_time_to_detect = _score5(
        lazy_gettext("Speed in detecting an attack"),
        baixo=lazy_gettext("did not improve"), alto=lazy_gettext("improved a lot"))
    learning_documentation = _score5(
        lazy_gettext("Recording what was investigated"),
        baixo=lazy_gettext("did not improve"), alto=lazy_gettext("improved a lot"))

    realism_attack_chain = _score5(
        lazy_gettext("Realism of the attack chain"),
        baixo=lazy_gettext("not much alike"), alto=lazy_gettext("very much alike"))
    realism_telemetry = _score5(
        lazy_gettext("Realism of the logs and events available in the SIEM"),
        baixo=lazy_gettext("not much alike"), alto=lazy_gettext("very much alike"))
    realism_pace = _score5(
        lazy_gettext("Realism of the pace and pressure"),
        baixo=lazy_gettext("not much alike"), alto=lazy_gettext("very much alike"))

    nps_recommend = _score10(
        lazy_gettext("How likely are you to recommend Hikari for cyber defense trainings?"),
        baixo=lazy_gettext("would not recommend"), alto=lazy_gettext("would certainly recommend"))

    most_valuable_technique = TextAreaField(
        lazy_gettext("Which technique or procedure helped most in solving the challenges? "
                     "Give an example."),
        validators=[OptionalValidator()],
    )
    biggest_learning_blocker = TextAreaField(
        lazy_gettext("What was the main obstacle during the competition, and how could it "
                     "be reduced?"),
        validators=[OptionalValidator()],
    )
    other_comments = TextAreaField(
        lazy_gettext("Anything else you want to tell us? (optional)"),
        validators=[OptionalValidator()],
    )

    submit = SubmitField(lazy_gettext("Submit answers"))


# Visual grouping for the template. Each tuple is (section_id, title,
# description, list of field names). The template walks this and renders
# matching form fields in order.
FIELD_GROUPS: Tuple[Tuple[str, str, str, Tuple[str, ...]], ...] = (
    (
        "background",
        lazy_gettext("Profile and prior exposure"),
        lazy_gettext("Tell us about your previous experience. It helps compare answers from "
                     "people with different backgrounds."),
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
        lazy_gettext("Competence self-assessment"),
        lazy_gettext("Rate how well you can do each task. Scale: 1 = I cannot do it; 5 = I "
                     "can do it on my own."),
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
        lazy_gettext("Tool fluency"),
        lazy_gettext("Say how well you know each tool. Scale: 1 = never used it; 5 = I can "
                     "teach someone else."),
        (
            "tool_kibana",
            "tool_kql",
            "tool_attack_framework",
            "tool_other_siem",
        ),
    ),
    (
        "tactics",
        lazy_gettext("Attack tactics practiced"),
        lazy_gettext("Mark the stages you recognized or investigated during the competition."),
        ("mitre_tactics_practised",),
    ),
    (
        "tlx",
        lazy_gettext("Perceived workload"),
        lazy_gettext("Answer about the effort the competition demanded from you. Each item "
                     "shows what 1 and 7 mean."),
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
        lazy_gettext("Perceived usability"),
        lazy_gettext("Answer about your experience using Hikari. Scale: 1 = strongly "
                     "disagree; 5 = strongly agree."),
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
        lazy_gettext("Perceived skill improvement"),
        lazy_gettext("Compare how much you knew before and after the competition. Scale: 1 "
                     "= did not improve; 5 = improved a lot."),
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
        lazy_gettext("Realism"),
        lazy_gettext("Rate how much the exercise resembles real work. Scale: 1 = not much "
                     "alike; 5 = very much alike."),
        (
            "realism_attack_chain",
            "realism_telemetry",
            "realism_pace",
        ),
    ),
    (
        "advocacy",
        lazy_gettext("Recommendation"),
        lazy_gettext("Use 0 if you would not recommend it and 10 if you would certainly "
                     "recommend it."),
        ("nps_recommend",),
    ),
    (
        "reflections",
        lazy_gettext("Optional remarks"),
        lazy_gettext("Record only facts or examples the previous scales do not capture."),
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
