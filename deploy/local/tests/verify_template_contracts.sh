#!/usr/bin/env bash
# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
# Verifies that no template asks a DTO for an attribute it leaves undeclared.
# Jinja only fails when somebody opens the page, and the page it took down was
# the SIEM entry point — the very button the competitor guide points to.

set -euo pipefail

cd "$(dirname "$0")/.."
python3 scripts/contratos_de_template.py
echo "PASS: cada template pede apenas o que o seu modelo entrega"
