"""Format binaire des points et des triangles, et calcul de la triangulation.

Toutes les valeurs binaires sont lues et écrites en petit-boutiste
(little-endian), comme décidé dans le plan de tests.
"""

import struct

Point = tuple[float, float]
Triangle = tuple[int, int, int]

_ENTETE = struct.Struct("<I")
_POINT = struct.Struct("<ff")
_TOLERANCE_CERCLE = 1e-10


def decoder_points(donnees: bytes) -> list[Point]:
    """Décoder un ensemble de points binaire.

    Les 4 premiers octets donnent le nombre de points, puis chaque point
    occupe 8 octets (X puis Y en float). Lève ValueError si la taille des
    données ne correspond pas exactement au nombre annoncé.
    """
    if len(donnees) < _ENTETE.size:
        raise ValueError("Données trop courtes pour contenir l'en-tête")
    (nombre,) = _ENTETE.unpack_from(donnees)
    taille_attendue = _ENTETE.size + nombre * _POINT.size
    if len(donnees) != taille_attendue:
        raise ValueError(
            f"{nombre} points annoncés : {taille_attendue} octets attendus, "
            f"{len(donnees)} reçus"
        )
    return list(_POINT.iter_unpack(memoryview(donnees)[_ENTETE.size :]))


def encoder_triangles(points: list[Point], triangles: list[Triangle]) -> bytes:
    """Écrire en binaire les sommets puis les indices des triangles.

    Lève ValueError si un triangle n'a pas trois indices ou cite un point
    qui n'existe pas.
    """
    indices = [indice for triangle in triangles for indice in triangle]
    if len(indices) != 3 * len(triangles):
        raise ValueError("Chaque triangle doit avoir exactement trois sommets")
    if indices and (min(indices) < 0 or max(indices) >= len(points)):
        raise ValueError("Un triangle cite un point qui n'existe pas")
    coordonnees = [valeur for point in points for valeur in point]
    return (
        struct.pack(f"<I{len(coordonnees)}f", len(points), *coordonnees)
        + struct.pack(f"<I{len(indices)}I", len(triangles), *indices)
    )


def _orientation(a: Point, b: Point, c: Point) -> float:
    """Double de l'aire signée de abc, positive si abc tourne à gauche."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _dans_le_cercle(a: Point, b: Point, c: Point, d: Point) -> bool:
    """Dire si d est strictement dans le cercle circonscrit de abc (sens direct).

    Une tolérance relative évite de basculer sans fin des arêtes entre
    points cocycliques à cause des erreurs d'arrondi.
    """
    adx, ady = a[0] - d[0], a[1] - d[1]
    bdx, bdy = b[0] - d[0], b[1] - d[1]
    cdx, cdy = c[0] - d[0], c[1] - d[1]
    a2 = adx * adx + ady * ady
    b2 = bdx * bdx + bdy * bdy
    c2 = cdx * cdx + cdy * cdy
    determinant = (
        a2 * (bdx * cdy - cdx * bdy)
        + b2 * (cdx * ady - adx * cdy)
        + c2 * (adx * bdy - bdx * ady)
    )
    ordre_de_grandeur = (
        a2 * (abs(bdx * cdy) + abs(cdx * bdy))
        + b2 * (abs(cdx * ady) + abs(adx * cdy))
        + c2 * (abs(adx * bdy) + abs(bdx * ady))
    )
    return determinant > _TOLERANCE_CERCLE * ordre_de_grandeur


class _Maillage:
    """Triangles stockés par arête orientée.

    `oppose[(a, b)] = c` signifie que le triangle (a, b, c), en sens direct,
    existe. Chaque triangle apparaît donc trois fois, une par arête.
    """

    def __init__(self, points: list[Point]) -> None:
        """Préparer un maillage vide sur ces points."""
        self.points = points
        self.oppose: dict[tuple[int, int], int] = {}

    def ajouter(self, a: int, b: int, c: int) -> None:
        """Ajouter le triangle abc, donné en sens direct."""
        self.oppose[(a, b)] = c
        self.oppose[(b, c)] = a
        self.oppose[(c, a)] = b

    def retirer(self, a: int, b: int, c: int) -> None:
        """Retirer le triangle abc, donné en sens direct."""
        del self.oppose[(a, b)], self.oppose[(b, c)], self.oppose[(c, a)]

    def legaliser(self, aretes: list[tuple[int, int]]) -> None:
        """Basculer les arêtes jusqu'à obtenir une triangulation de Delaunay.

        Algorithme de Lawson : une arête est basculée si le sommet opposé
        d'un côté est dans le cercle circonscrit du triangle de l'autre côté.
        """
        p = self.points
        while aretes:
            a, b = aretes.pop()
            c = self.oppose.get((a, b))
            d = self.oppose.get((b, a))
            if c is None or d is None:
                continue
            # Si d est dans le cercle de abc, le quadrilatère adbc est
            # forcément convexe : la bascule est toujours possible.
            if not _dans_le_cercle(p[a], p[b], p[c], p[d]):
                continue
            self.retirer(a, b, c)
            self.retirer(b, a, d)
            self.ajouter(a, d, c)
            self.ajouter(d, b, c)
            aretes.extend(((a, d), (d, b), (b, c), (c, a)))

    def triangles(self) -> list[Triangle]:
        """Lister chaque triangle une seule fois."""
        return [
            (a, b, c)
            for (a, b), c in self.oppose.items()
            if a < b and a < c
        ]


def _verifier_triangulable(points: list[Point]) -> None:
    """Lever ValueError si les points ne permettent aucun triangle."""
    if len(points) < 3:
        raise ValueError("Il faut au moins trois points pour trianguler")
    if len(set(points)) != len(points):
        raise ValueError("L'ensemble contient des points en double")


def trianguler(points: list[Point]) -> list[Triangle]:
    """Trianguler selon Delaunay et renvoyer les indices des sommets.

    Les points sont ajoutés par ordre lexicographique : chaque nouveau point
    est hors de l'enveloppe convexe courante et se relie aux arêtes de
    l'enveloppe qu'il voit. Les arêtes sont ensuite basculées (Lawson) pour
    respecter le critère de Delaunay.

    Lève ValueError s'il y a moins de trois points, des doublons, ou si tous
    les points sont alignés.
    """
    _verifier_triangulable(points)
    ordre = sorted(range(len(points)), key=points.__getitem__)
    p = points

    # Premiers points alignés, jusqu'au premier qui forme un vrai triangle.
    debut = ordre[0], ordre[1]
    k = 2
    while k < len(ordre) and _orientation(p[debut[0]], p[debut[1]], p[ordre[k]]) == 0:
        k += 1
    if k == len(ordre):
        raise ValueError("Tous les points sont alignés")
    chaine, sommet = ordre[:k], ordre[k]

    maillage = _Maillage(points)
    suivant: dict[int, int] = {}
    a_gauche = _orientation(p[chaine[0]], p[chaine[1]], p[sommet]) > 0
    for u, v in zip(chaine, chaine[1:], strict=False):
        if a_gauche:
            maillage.ajouter(u, v, sommet)
        else:
            maillage.ajouter(v, u, sommet)
    # L'enveloppe est parcourue en sens direct.
    enveloppe = [*chaine, sommet] if a_gauche else [chaine[0], sommet, *chaine[:0:-1]]
    for u, v in zip(enveloppe, enveloppe[1:] + enveloppe[:1], strict=True):
        suivant[u] = v
    precedent = {v: u for u, v in suivant.items()}
    maillage.legaliser(list(maillage.oppose))

    dernier = sommet
    for nouveau in ordre[k + 1 :]:
        q = p[nouveau]
        # Le dernier point ajouté est sur l'enveloppe et voit le nouveau.
        gauche = dernier
        if _orientation(p[gauche], p[suivant[gauche]], q) >= 0:
            gauche = precedent[gauche]
        droite = suivant[gauche]
        while _orientation(p[precedent[gauche]], p[gauche], q) < 0:
            gauche = precedent[gauche]
        while _orientation(p[droite], p[suivant[droite]], q) < 0:
            droite = suivant[droite]

        aretes = []
        u = gauche
        while u != droite:
            v = suivant[u]
            maillage.ajouter(v, u, nouveau)
            aretes.append((u, v))
            if u != gauche:
                del suivant[u], precedent[u]
            u = v
        suivant[gauche], precedent[nouveau] = nouveau, gauche
        suivant[nouveau], precedent[droite] = droite, nouveau
        maillage.legaliser(aretes)
        dernier = nouveau

    return maillage.triangles()
