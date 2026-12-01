"""Client HTTP du PointSetManager, basé uniquement sur la bibliothèque standard."""

from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import urlopen

from .api import RecupererPoints


def creer_recuperateur(url_base: str, delai: float = 5.0) -> RecupererPoints:
    """Créer une fonction qui récupère un PointSet auprès du PointSetManager.

    La fonction renvoyée appelle `GET {url_base}/pointset/{identifiant}` et
    renvoie le statut HTTP et le corps de la réponse. Une erreur réseau
    (connexion refusée, délai dépassé...) est propagée sous forme d'OSError.
    """
    url_base = url_base.rstrip("/")

    def recuperer_points(identifiant: str) -> tuple[int, bytes]:
        """Récupérer un PointSet par son identifiant."""
        url = f"{url_base}/pointset/{quote(identifiant, safe='')}"
        try:
            with urlopen(url, timeout=delai) as reponse:
                return reponse.status, reponse.read()
        except HTTPError as erreur:
            with erreur:
                return erreur.code, erreur.read()

    return recuperer_points
