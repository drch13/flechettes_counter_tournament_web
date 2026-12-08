"""Règles du jeu : zones des lancers, modes Toujours plus / 501 / 301,
sous-modes Normal / Sadique, bust, vainqueur d'un match.

fonctions pures, sans dépendance Flask ni SQLite (testables unitairement).
"""
import re

MODES = ("toujours_plus", "501", "301")
SOUS_MODES = ("normal", "sadique")
NB_MANCHES = 10
LANCERS_PAR_MANCHE = 3

_ZONE_RE = re.compile(r"^([SDT])?(\d{1,2})$", re.IGNORECASE)
_RATE = {"X", "RATE", "MISS", "0"}


def parse_zone(zone):
    """Convertit une zone saisie en (points_bruts, est_rate).

    'X' = raté (0) ; '25' = 25 ; 'B' = 50 (bull) ;
    '5' ou 'S5' = 5 ; 'D16' = 32 ; 'T20' = 60.
    Lève ValueError si la zone est invalide.
    """
    z = str(zone).strip().upper()
    if z in _RATE:
        return 0, True
    if z in ("B", "BULL", "50"):
        return 50, False
    if z == "25":
        return 25, False
    m = _ZONE_RE.match(z)
    if not m:
        raise ValueError(f"Zone invalide : {zone!r}")
    prefix = (m.group(1) or "S").upper()
    num = int(m.group(2))
    if not 1 <= num <= 20:
        raise ValueError(f"Numéro de secteur invalide : {num} (1-20 attendu)")
    return num * {"S": 1, "D": 2, "T": 3}[prefix], False


def target_du_mode(mode):
    return {"toujours_plus": 0, "501": 501, "301": 301}[mode]


def calculer_manche(mode, sous_mode, lancers, reste_avant=None, max_depuis_rate=0):
    """Calcule le résultat d'une manche pour UN joueur.

    lancers        : liste de zones (str), dans l'ordre (3 max)
    reste_avant    : reste du joueur avant la manche (modes 501/301) ; ignoré sinon
    max_depuis_rate: sous-mode sadique "toujours_plus" : max des points bruts des
                     lancers précédents depuis le dernier raté (0 au début de partie)

    Retourne un dict :
      score        points retenus pour la manche
      bust         True si la manche est annulée (501/301, dépassement)
      cloturee     True si la manche s'arrête prématurément (raté sadique en 501/301)
      victoire     True si le joueur atteint exactement 0 (501/301)
      reste_apres  reste après la manche (501/301), None en toujours_plus
      nouveau_max  max_depuis_rate à propager pour la suite
      details      [(zone, points_bruts, points_retenus), ...]
    """
    if len(lancers) > LANCERS_PAR_MANCHE:
        raise ValueError("Trop de lancers pour une manche (3 max)")

    details = []
    score = 0
    bust = False
    cloturee = False
    victoire = False
    reste = reste_avant
    nouveau_max = max_depuis_rate

    for zone in lancers:
        brut, est_rate = parse_zone(zone)
        retenus = brut
        if mode == "toujours_plus":
            if est_rate and sous_mode == "sadique":
                # le raté soustrait le max des lancers précédents depuis le dernier raté
                retenus = -nouveau_max
                nouveau_max = 0
            elif not est_rate:
                nouveau_max = max(nouveau_max, brut)
            score += retenus
            details.append((zone.upper(), brut, retenus))
        else:  # 501 / 301
            if est_rate and sous_mode == "sadique":
                # le raté clôt prématurément la manche
                cloturee = True
                details.append((zone.upper(), 0, 0))
                break
            reste = reste - brut
            if reste == 0:
                victoire = True
                score += retenus
                details.append((zone.upper(), brut, retenus))
                break
            if reste < 0 or reste == 1:
                # bust : toute la manche est annulée
                bust = True
                details.append((zone.upper(), brut, 0))
                break
            score += retenus
            details.append((zone.upper(), brut, retenus))

    if bust:
        score = 0
        reste = reste_avant
        details = [(z, b, 0) for (z, b, _r) in details]

    return {
        "score": score,
        "bust": bust,
        "cloturee": cloturee,
        "victoire": victoire,
        "reste_apres": None if mode == "toujours_plus" else reste,
        "nouveau_max": nouveau_max,
        "details": details,
    }


def cloturer_match(mode, total_j1, total_j2, reste_j1=None, reste_j2=None,
                   victoire_j1=False, victoire_j2=False, manche_victoire=None):
    """Détermine le vainqueur et les points de match à l'issue d'un match.

    Retourne (vainqueur, points_j1, points_j2, manches_gagnantes) où vainqueur
    vaut 'j1', 'j2' ou None (match nul).

    Règles :
      - toujours_plus : plus grand total gagne (3 pts) ; égalité = nul (1 pt chacun)
      - 501/301 : atteindre exactement 0 = victoire (3 pts) ; manches_gagnantes
        = numéro de la manche de la victoire (pour le Hall of Fame)
      - 501/301 sans victoire après 10 manches : le plus petit reste gagne mais
        ne marque que 1 point de match (0 pour l'autre) ; égalité = nul (1 pt chacun)
    """
    if mode == "toujours_plus":
        if total_j1 > total_j2:
            return "j1", 3, 0, None
        if total_j2 > total_j1:
            return "j2", 0, 3, None
        return None, 1, 1, None
    if victoire_j1 and not victoire_j2:
        return "j1", 3, 0, manche_victoire
    if victoire_j2 and not victoire_j1:
        return "j2", 0, 3, manche_victoire
    if reste_j1 < reste_j2:
        return "j1", 1, 0, None
    if reste_j2 < reste_j1:
        return "j2", 0, 1, None
    return None, 1, 1, None
