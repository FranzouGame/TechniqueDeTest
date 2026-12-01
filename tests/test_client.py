"""Tests du client HTTP face à un faux PointSetManager lancé localement."""

import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import pytest

from triangulator import creer_application
from triangulator.__main__ import main
from triangulator.client import creer_recuperateur

from .conftest import CARRE, IDENTIFIANT, encoder_points, lire_triangles

ABSENT = "00000000-0000-0000-0000-000000000000"
LENT = "11111111-1111-1111-1111-111111111111"


class FauxManager(BaseHTTPRequestHandler):
    """Répond comme le PointSetManager selon l'identifiant demandé."""

    chemins: list[str] = []

    def do_GET(self):
        """Renvoyer le carré, une 404 ou répondre trop tard."""
        FauxManager.chemins.append(self.path)
        if self.path == f"/pointset/{LENT}":
            time.sleep(1)
        if self.path == f"/pointset/{IDENTIFIANT}":
            corps, statut = encoder_points(CARRE), 200
            type_ = "application/octet-stream"
        else:
            corps, statut, type_ = b'{"code":"NOT_FOUND"}', 404, "application/json"
        try:
            self.send_response(statut)
            self.send_header("Content-Type", type_)
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)
        except OSError:
            pass  # le client a abandonné après son délai

    def log_message(self, *arguments):
        """Ne rien afficher pendant les tests."""


@pytest.fixture
def url_manager():
    """Lancer le faux PointSetManager sur un port libre."""
    FauxManager.chemins = []
    serveur = ThreadingHTTPServer(("127.0.0.1", 0), FauxManager)
    serveur.daemon_threads = True
    fil = threading.Thread(target=serveur.serve_forever, daemon=True)
    fil.start()
    yield f"http://127.0.0.1:{serveur.server_address[1]}/"
    serveur.shutdown()
    serveur.server_close()


@pytest.fixture
def url_fermee():
    """Donner l'URL d'un port sur lequel personne n'écoute."""
    with socket.socket() as prise:
        prise.bind(("127.0.0.1", 0))
        port = prise.getsockname()[1]
    return f"http://127.0.0.1:{port}"


def test_client_recupere_le_pointset(url_manager):
    """Appeler la bonne route et renvoyer le statut et le binaire."""
    statut, corps = creer_recuperateur(url_manager)(IDENTIFIANT)
    assert (statut, corps) == (200, encoder_points(CARRE))
    assert FauxManager.chemins == [f"/pointset/{IDENTIFIANT}"]


def test_client_renvoie_le_statut_d_erreur(url_manager):
    """Transmettre la 404 au lieu de lever une exception."""
    statut, _ = creer_recuperateur(url_manager)(ABSENT)
    assert statut == 404


def test_client_leve_oserror_si_injoignable(url_fermee):
    """Une connexion refusée devient une OSError."""
    with pytest.raises(OSError):
        creer_recuperateur(url_fermee, delai=1)(IDENTIFIANT)


def test_client_leve_oserror_si_trop_lent(url_manager):
    """Un délai dépassé devient une OSError."""
    with pytest.raises(OSError):
        creer_recuperateur(url_manager, delai=0.2)(LENT)


def test_bout_en_bout_avec_un_vrai_appel_http(url_manager):
    """Enchaîner l'API et le client HTTP réel jusqu'aux triangles."""
    application = creer_application(creer_recuperateur(url_manager))
    reponse = application.test_client().get(f"/triangulation/{IDENTIFIANT}")
    assert reponse.status_code == 200
    points, triangles = lire_triangles(reponse.data)
    assert points == CARRE
    assert len(triangles) == 2


@pytest.mark.parametrize(
    ("identifiant", "statut"),
    [(ABSENT, 404), (IDENTIFIANT, 503)],
    ids=["absent", "injoignable"],
)
def test_bout_en_bout_erreurs(url_manager, url_fermee, identifiant, statut):
    """Propager la 404 du manager, et 503 si le manager est éteint."""
    url = url_manager if statut == 404 else url_fermee
    application = creer_application(creer_recuperateur(url, delai=1))
    reponse = application.test_client().get(f"/triangulation/{identifiant}")
    assert reponse.status_code == statut
    assert set(reponse.get_json()) == {"code", "message"}


def test_main_lance_le_serveur_avec_les_options():
    """Passer l'adresse et le port à Flask et le manager au client."""
    with (
        patch("flask.Flask.run") as lancer,
        patch("triangulator.__main__.creer_recuperateur") as creer,
    ):
        main(["--host", "0.0.0.0", "--port", "9000", "--manager", "http://psm:80"])
    lancer.assert_called_once_with(host="0.0.0.0", port=9000)
    creer.assert_called_once_with("http://psm:80", 5.0)
