from math import hypot
from UniteRomaine import Legionnaire, Trebuchet
from UniteParthes import UniteCataphract, UniteArchers
from chateau import Chateau

# Coins de la carte en vue iso (cf. convertisseur_iso de map.py : W = petit x, grand y)
COINS = {"W": (12, 108), "E": (108, 12), "N": (12, 12), "S": (108, 108)}


def placer_en_grille(battlefield, classe, nombre, centre_x, centre_y, espacement, uid_depart):
    # Place `nombre` unites en carre autour de (centre_x, centre_y), en sautant les places occupees
    uid = uid_depart
    places = 0
    cote = 1
    while cote * cote < nombre:
        cote += 1
    rayon_recherche = 0
    while places < nombre:
        for i in range(-rayon_recherche, cote + rayon_recherche):
            for j in range(-rayon_recherche, cote + rayon_recherche):
                if places >= nombre:
                    break
                x = centre_x + (i - cote / 2) * espacement
                y = centre_y + (j - cote / 2) * espacement
                unite = classe(uid, x, y)
                if battlefield.position_libre(unite, x, y):
                    battlefield.ajouter_unite(unite)
                    uid += 1
                    places += 1
        rayon_recherche += 1
    return uid


def placer_armees(battlefield, n_legionnaires, n_trebuchets, n_cataphracts, n_archers, roman_start_position="W"):
    rx, ry = COINS[roman_start_position]
    cx, cy = battlefield.centre

    # Romains dans leur coin, trebuchets derriere les legionnaires
    uid = placer_en_grille(battlefield, Legionnaire, n_legionnaires, rx, ry, 1.0, 0)
    vx, vy = cx - rx, cy - ry  # direction coin -> chateau
    norme = hypot(vx, vy)
    vx, vy = vx / norme, vy / norme
    uid = placer_en_grille(battlefield, Trebuchet, n_trebuchets, rx - 6 * vx, ry - 6 * vy, 2.0, uid)

    # Parthes a ~15 cases du chateau, entre lui et les Romains
    px, py = cx - 15 * vx, cy - 15 * vy
    uid = placer_en_grille(battlefield, UniteCataphract, n_cataphracts, px + 4 * vy, py - 4 * vx, 1.0, uid)
    uid = placer_en_grille(battlefield, UniteArchers, n_archers, px - 4 * vy, py + 4 * vx, 1.0, uid)

def creer_carrhae(battlefield, n_legionnaires=60, n_trebuchets=3, n_cataphracts=20, n_archers=20, roman_start_position="W"):
    placer_armees(battlefield, n_legionnaires, n_trebuchets, n_cataphracts, n_archers, roman_start_position)
    uid = max(u.uid for u in battlefield.unites) + 1
    battlefield.castle = Chateau(uid, *battlefield.centre)
    battlefield.ajouter_unite(battlefield.castle)
