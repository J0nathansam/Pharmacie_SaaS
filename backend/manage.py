#!/usr/bin/env python
"""Point d'entrée Django du projet Pharmacie SaaS."""
import os
import sys


def main() -> None:
    # En developpement, le .env local definit config.settings.dev.
    # Sur l'hebergeur, DJANGO_SETTINGS_MODULE=config.settings.prod est impose
    # dans l'environnement (voir deploy.sh / docs/DEPLOIEMENT.md).
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
