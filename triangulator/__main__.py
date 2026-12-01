"""Lancement du serveur : `python -m triangulator --manager http://hote:port`."""

import argparse

from .api import creer_application
from .client import creer_recuperateur


def main(arguments: list[str] | None = None) -> None:
    """Lire les options de la ligne de commande et lancer le serveur."""
    analyseur = argparse.ArgumentParser(description="Service de triangulation")
    analyseur.add_argument("--host", default="127.0.0.1", help="adresse d'écoute")
    analyseur.add_argument("--port", type=int, default=8000, help="port d'écoute")
    analyseur.add_argument(
        "--manager",
        default="http://127.0.0.1:5000",
        help="URL de base du PointSetManager",
    )
    analyseur.add_argument(
        "--delai", type=float, default=5.0, help="délai maximal d'appel au manager"
    )
    options = analyseur.parse_args(arguments)
    application = creer_application(creer_recuperateur(options.manager, options.delai))
    application.run(host=options.host, port=options.port)


if __name__ == "__main__":
    main()
