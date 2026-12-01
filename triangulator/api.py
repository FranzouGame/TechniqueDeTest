"""API Flask du Triangulator, avec un PointSetManager remplaçable."""

import re
from collections.abc import Callable

from flask import Flask, Response, jsonify

from .core import decoder_points, encoder_triangles, trianguler

RecupererPoints = Callable[[str], tuple[int, bytes]]

_FORMAT_UUID = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)


def _erreur(statut: int, code: str, message: str) -> tuple[Response, int]:
    """Construire une réponse d'erreur conforme au schéma Error."""
    return jsonify(code=code, message=message), statut


def creer_application(recuperer_points: RecupererPoints) -> Flask:
    """Créer l'application avec une fonction qui récupère les points.

    Cette fonction reçoit un UUID et renvoie un statut HTTP et un corps binaire.
    Elle peut lever OSError en cas de panne réseau.
    """
    application = Flask(__name__)

    @application.get("/triangulation/<identifiant>")
    def obtenir_triangulation(identifiant: str):
        """Répondre à une demande de triangulation."""
        if not _FORMAT_UUID.fullmatch(identifiant):
            return _erreur(
                400, "INVALID_POINT_SET_ID", "L'identifiant doit être un UUID."
            )
        try:
            statut, donnees = recuperer_points(identifiant)
        except OSError:
            return _erreur(
                503,
                "POINT_SET_MANAGER_UNREACHABLE",
                "Le PointSetManager est injoignable.",
            )
        if statut == 404:
            return _erreur(
                404, "POINT_SET_NOT_FOUND", "Aucun PointSet ne porte cet identifiant."
            )
        if statut != 200:
            return _erreur(
                503,
                "POINT_SET_MANAGER_UNAVAILABLE",
                "Le PointSetManager n'a pas pu fournir le PointSet.",
            )
        try:
            points = decoder_points(donnees)
        except ValueError:
            return _erreur(
                500, "INVALID_POINT_SET", "Le PointSet reçu est mal formé."
            )
        try:
            triangles = trianguler(points)
        except ValueError:
            return _erreur(
                500,
                "TRIANGULATION_FAILED",
                "La triangulation est impossible pour cet ensemble de points.",
            )
        return Response(
            encoder_triangles(points, triangles),
            mimetype="application/octet-stream",
        )

    return application
