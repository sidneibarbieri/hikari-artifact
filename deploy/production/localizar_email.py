"""Atualiza apenas os textos padrão legados de recuperação de senha."""

import argparse

from CTFd import create_app
from CTFd.utils import get_config, set_config
from CTFd.utils.email import (
    DEFAULT_PASSWORD_CHANGE_ALERT_BODY,
    DEFAULT_PASSWORD_CHANGE_ALERT_SUBJECT,
    DEFAULT_PASSWORD_RESET_BODY,
    DEFAULT_PASSWORD_RESET_SUBJECT,
)

TEXTOS = {
    "password_reset_subject": (
        ("Password Reset Request from {ctf_name}",),
        DEFAULT_PASSWORD_RESET_SUBJECT,
    ),
    "password_reset_body": (
        (
            "Did you initiate a password reset on {ctf_name}? "
            "If you didn't initiate this request you can ignore this email. \n\n"
            "Click the following link to reset your password:\n{url}\n\n"
            "If the link is not clickable, try copying and pasting it into your browser.",
        ),
        DEFAULT_PASSWORD_RESET_BODY,
    ),
    "password_change_alert_subject": (
        ("Password Change Confirmation for {ctf_name}",),
        DEFAULT_PASSWORD_CHANGE_ALERT_SUBJECT,
    ),
    "password_change_alert_body": (
        (
            "Your password for {ctf_name} has been changed.\n\n"
            "If you didn't request a password change you can reset your password here:\n{url}\n\n"
            "If the link is not clickable, try copying and pasting it into your browser.",
            "Your password for {ctf_name} has been changed.\n\n"
            "If you didn't request a password change you can reset your password here: {url}",
        ),
        DEFAULT_PASSWORD_CHANGE_ALERT_BODY,
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        for key, (old_values, new_value) in TEXTOS.items():
            current_value = get_config(key)
            if current_value in old_values:
                if args.apply:
                    set_config(key, new_value)
                print(f"{key}: {'updated' if args.apply else 'would update'}")
            elif current_value == new_value or current_value is None:
                print(f"{key}: already current")
            else:
                print(f"{key}: custom value preserved")


if __name__ == "__main__":
    main()
