from flask_babel import lazy_gettext as _l
from wtforms import BooleanField, RadioField, StringField, TextAreaField
from wtforms.validators import InputRequired

from CTFd.forms import BaseForm
from CTFd.forms.fields import SubmitField


class NotificationForm(BaseForm):
    title = StringField(_l("Title"), description=_l("Title shown to users"))
    content = TextAreaField(
        _l("Content"),
        description=_l("Notification message. Accepts HTML and Markdown."),
    )
    type = RadioField(
        _l("Notification type"),
        choices=[
            ("toast", _l("Toast")),
            ("alert", _l("Alert")),
            ("background", _l("Background")),
        ],
        default="toast",
        description=_l("How the notification reaches users"),
        validators=[InputRequired()],
    )
    sound = BooleanField(
        _l("Play sound"),
        default=True,
        description=_l("Plays a sound when the user receives the notification"),
    )
    submit = SubmitField(_l("Send"))
