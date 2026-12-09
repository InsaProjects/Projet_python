"""Visualisation temporaire en vue isometrique de la simulation. Lancer : python Affichage_temp.py

Necessite herbe.png et chateau.png dans le meme dossier.

Camera   : ZQSD ou fleches = deplacer | molette = zoom | clic gauche + glisser = deplacer
           clic sur la minimap = aller a cet endroit | C = recentrer sur le chateau
Jeu      : ESPACE = pause | PAGE HAUT / PAGE BAS = vitesse de simulation
Affichage: F3 = stats de lag (ms) | F1 = aide | ECHAP = quitter
Rouge = Romains (legionnaire, trebuchet) | bleu = Parthes (cataphract, archer a cheval)
Anneau sous l'unite = sa zone de collision | anneau blanc = attaque en cours | PV affiches si blesse
"""
import math
import os
from collections import deque
from time import perf_counter

import pygame

from Arbirtre import Arbirtre
from Battlefield import Battlefield
from placement import creer_carrhae
from SimpleIA import MajorBedlam

DOSSIER = os.path.dirname(os.path.abspath(__file__))

# --- Reglages -------------------------------------------------------------------------------
LARGEUR, HAUTEUR = 1280, 720
TUILE_W, TUILE_H = 64, 32            # memes valeurs que map.py
NB_TUILES = 120
ZOOM_MIN, ZOOM_MAX = 0.15, 2.5
ECHELLE_SPRITES = 1.0                # taille des unites par rapport a la tuile
DT = 0.05                            # pas de simulation (secondes de jeu)
BUDGET_SIM_MS = 25                   # au-dela, on abandonne le retard pour garder l'affichage fluide
VITESSES = [0.5, 1, 2, 5, 10, 20, 50]
VITESSE_CAMERA = 700                 # pixels / seconde
MINI_TAILLE = 170
MINI_X, MINI_Y = LARGEUR - MINI_TAILLE - 15, 15
K = 4                                # sprites dessines en x4 puis reduits (lissage)

ROUGE, BLEU = (205, 50, 50), (55, 105, 235)
VERT_SOL = (72, 122, 56)


# --- Camera isometrique (meme projection que map.py) ------------------------------------------
class Camera:
    def __init__(self):
        self.zoom = 0.45
        self.ox = 0.0
        self.oy = 0.0
        self.centrer_sur(NB_TUILES / 2, NB_TUILES / 2)

    def iso(self, x, y):
        return ((x - y) * TUILE_W / 2 * self.zoom + self.ox,
                (x + y) * TUILE_H / 2 * self.zoom + self.oy)

    def inverse(self, sx, sy):
        u = (sx - self.ox) / (TUILE_W / 2 * self.zoom)   # x - y
        v = (sy - self.oy) / (TUILE_H / 2 * self.zoom)   # x + y
        return (u + v) / 2, (v - u) / 2

    def centrer_sur(self, x, y):
        self.ox = self.oy = 0.0
        sx, sy = self.iso(x, y)
        self.ox, self.oy = LARGEUR / 2 - sx, HAUTEUR / 2 - sy

    def zoomer(self, facteur, ecran_x, ecran_y):  # le point sous la souris reste fixe
        wx, wy = self.inverse(ecran_x, ecran_y)
        self.zoom = min(ZOOM_MAX, max(ZOOM_MIN, self.zoom * facteur))
        sx, sy = self.iso(wx, wy)
        self.ox += ecran_x - sx
        self.oy += ecran_y - sy


# --- Statistiques de lag ----------------------------------------------------------------------
class Stats:
    def __init__(self, taille=120):
        self.s = {}
        self.taille = taille
        self.sim_abandonnee = 0.0          # secondes de jeu perdues faute de temps de calcul

    def ajouter(self, nom, valeur_ms):
        self.s.setdefault(nom, deque(maxlen=self.taille)).append(valeur_ms)

    def moy(self, nom):
        v = self.s.get(nom)
        return sum(v) / len(v) if v else 0.0

    def max(self, nom):
        v = self.s.get(nom)
        return max(v) if v else 0.0

    def nb_au_dessus(self, nom, seuil):
        return sum(1 for x in self.s.get(nom, ()) if x > seuil)


class IAChronometree:
    """Enveloppe une IA pour mesurer le temps passe dans decider() (sans la modifier)."""

    def __init__(self, ia):
        self.ia = ia
        self.cumul_ms = 0.0

    def decider(self, unites):
        t = perf_counter()
        ordres = self.ia.decider(unites)
        self.cumul_ms += (perf_counter() - t) * 1000
        return ordres


# --- Sprites dessines en code (taille moyenne) ------------------------------------------------
def _surf(w, h):
    return pygame.Surface((int(w * K), int(h * K)), pygame.SRCALPHA)


def _p(*v):  # rectangle / ellipse : (x, y, w, h) en coordonnees "sprite"
    return [int(a * K) for a in v]


def _pts(*points):
    return [(int(x * K), int(y * K)) for x, y in points]


def _ligne(s, couleur, a, b, epaisseur):
    pygame.draw.line(s, couleur, (int(a[0] * K), int(a[1] * K)), (int(b[0] * K), int(b[1] * K)),
                     max(1, int(epaisseur * K)))


def _cercle(s, couleur, centre, rayon):
    pygame.draw.circle(s, couleur, (int(centre[0] * K), int(centre[1] * K)), max(1, int(rayon * K)))


def _ombre(s, x, y, w, h):
    pygame.draw.ellipse(s, (0, 0, 0, 80), _p(x, y, w, h))


PEAU = (205, 160, 120)


def sprite_legionnaire():
    s = _surf(26, 38)
    _ombre(s, 4, 33, 18, 4)
    for x in (9, 14):                                                       # jambes + sandales
        pygame.draw.rect(s, PEAU, _p(x, 25, 3, 8))
        pygame.draw.rect(s, (95, 60, 35), _p(x - 0.5, 31, 4, 2.5))
    pygame.draw.polygon(s, (190, 40, 40), _pts((8, 14), (18, 14), (19.5, 27), (6.5, 27)))    # tunique
    pygame.draw.polygon(s, (150, 150, 160), _pts((8, 14), (18, 14), (17, 17.5), (9, 17.5)))  # armure
    pygame.draw.rect(s, (90, 60, 30), _p(7.5, 22, 11, 2))
    _ligne(s, PEAU, (18, 15), (22, 21), 2)
    _ligne(s, (125, 95, 55), (22, 6), (22, 33), 1.1)                                          # pilum
    pygame.draw.polygon(s, (210, 215, 225), _pts((22, 0.5), (20.6, 7), (23.4, 7)))
    _cercle(s, PEAU, (13, 10), 3.6)                                                           # tete
    pygame.draw.ellipse(s, (170, 175, 190), _p(9, 5, 8, 6.2))                                 # casque
    pygame.draw.polygon(s, (200, 40, 40), _pts((10.5, 5.6), (15.5, 5.6), (14.5, 2), (11.5, 2)))
    pygame.draw.rect(s, (150, 28, 28), _p(2.5, 14, 8, 15), border_radius=int(1.5 * K))        # scutum
    pygame.draw.rect(s, (235, 190, 60), _p(2.5, 14, 8, 15), int(0.9 * K), border_radius=int(1.5 * K))
    _cercle(s, (235, 190, 60), (6.5, 21.5), 1.5)
    return s, (13, 35)


def _cheval(s, ox, oy, robe, caparacon, bord):
    for x in (ox + 6, ox + 10, ox + 24, ox + 28):                                             # pattes
        _ligne(s, (70, 50, 35), (x, oy + 14), (x, oy + 23), 2.2)
    pygame.draw.ellipse(s, robe, _p(ox + 2, oy + 5, 31, 14))                                  # corps
    pygame.draw.ellipse(s, caparacon, _p(ox + 5, oy + 7, 25, 10))
    pygame.draw.ellipse(s, bord, _p(ox + 5, oy + 7, 25, 10), int(0.9 * K))
    pygame.draw.polygon(s, robe, _pts((ox + 29, oy + 8), (ox + 36, oy), (ox + 41, oy + 4),
                                      (ox + 36, oy + 10), (ox + 32, oy + 14)))                # encolure + tete
    _cercle(s, (20, 20, 20), (ox + 38, oy + 3.5), 0.7)
    _ligne(s, (60, 45, 35), (ox + 3, oy + 8), (ox - 2, oy + 17), 1.8)                          # queue


def sprite_cataphract():
    s = _surf(50, 46)
    _ombre(s, 4, 38, 38, 6)
    _cheval(s, 4, 15, (120, 85, 55), (40, 70, 190), (225, 225, 235))
    pygame.draw.polygon(s, (45, 80, 200), _pts((20, 9), (30, 9), (31, 22), (19, 22)))         # cavalier cuirasse
    for y in (12, 15, 18):
        _ligne(s, (200, 205, 220), (20, y), (30.5, y), 0.8)
    _cercle(s, PEAU, (25, 6), 3)
    pygame.draw.polygon(s, (190, 195, 210), _pts((21.5, 6.5), (28.5, 6.5), (27.5, 2.5), (25, 0.5), (22.5, 2.5)))
    _ligne(s, (140, 110, 70), (24, 16), (48, 9), 1.2)                                         # lance
    pygame.draw.polygon(s, (215, 220, 230), _pts((48, 7.8), (50, 9), (48, 10.6)))
    return s, (25, 38)


def sprite_archer():
    s = _surf(46, 44)
    _ombre(s, 4, 36, 34, 5)
    _cheval(s, 3, 14, (205, 170, 120), (110, 175, 245), (255, 255, 255))
    pygame.draw.polygon(s, (110, 180, 250), _pts((19, 10), (27, 10), (28, 21), (18, 21)))
    _cercle(s, PEAU, (23, 7), 2.8)
    pygame.draw.polygon(s, (60, 110, 200), _pts((20, 6), (26, 6), (25, 2.5), (21, 2.5)))      # bonnet
    arc = [(34, 6), (38, 9), (39.5, 14), (38, 19), (34, 22)]                                   # arc
    pygame.draw.lines(s, (120, 80, 45), False, _pts(*arc), int(1.3 * K))
    _ligne(s, (235, 235, 235), arc[0], arc[-1], 0.4)
    _ligne(s, PEAU, (26, 14), (34, 14), 1.6)                                                   # bras
    return s, (23, 37)


def sprite_trebuchet(deploye):
    s = _surf(70, 62)
    _ombre(s, 6, 52, 58, 8)
    bois, sombre = (140, 100, 60), (90, 62, 38)
    _ligne(s, sombre, (8, 50), (62, 50), 3)                                                    # chassis
    for x in (16, 54):                                                                         # roues
        _cercle(s, (70, 50, 35), (x, 53), 5)
        _cercle(s, bois, (x, 53), 3)
    if deploye:
        _ligne(s, bois, (18, 49), (35, 16), 3)                                                 # portique en A
        _ligne(s, bois, (52, 49), (35, 16), 3)
        _ligne(s, (170, 125, 75), (12, 40), (60, 5), 3)                                        # bras leve
        pygame.draw.rect(s, (60, 60, 65), _p(6, 38, 12, 11))                                   # contrepoids
        _ligne(s, (200, 190, 150), (60, 5), (66, 22), 0.8)                                     # fronde
        _cercle(s, (120, 120, 125), (66, 23), 2)
    else:
        _ligne(s, (170, 125, 75), (10, 42), (62, 38), 3)                                       # bras couche
        _ligne(s, bois, (24, 49), (28, 37), 3)
        _ligne(s, bois, (46, 49), (42, 37), 3)
        pygame.draw.rect(s, (60, 60, 65), _p(6, 38, 11, 11))
    _ligne(s, (90, 60, 35), (40, 38), (40, 24), 0.8)                                           # drapeau romain
    pygame.draw.polygon(s, (200, 40, 40), _pts((40, 24), (48, 26.5), (40, 29)))
    return s, (35, 55)


FABRIQUES = {
    "Legionnaire": lambda: sprite_legionnaire(),
    "UniteCataphract": lambda: sprite_cataphract(),
    "UniteArchers": lambda: sprite_archer(),
    "Trebuchet": lambda: sprite_trebuchet(False),
    "Trebuchet_deploye": lambda: sprite_trebuchet(True),
}


class Sprites:
    def __init__(self):
        self.hd = {nom: f() for nom, f in FABRIQUES.items()}      # (surface x4, point d'ancrage)
        self.cache = {}

    def obtenir(self, nom, zoom, retourne):
        z = max(1, round(zoom * ECHELLE_SPRITES * 20))            # zoom quantifie pour limiter le cache
        cle = (nom, z, retourne)
        if cle not in self.cache:
            if len(self.cache) > 300:
                self.cache.clear()
            surface, (ax, ay) = self.hd[nom]
            f = z / 20 / K
            taille = (max(2, int(surface.get_width() * f)), max(2, int(surface.get_height() * f)))
            petit = pygame.transform.smoothscale(surface, taille)
            ancre = (ax * K * f, ay * K * f)
            if retourne:
                petit = pygame.transform.flip(petit, True, False)
                ancre = (taille[0] - ancre[0], ancre[1])
            self.cache[cle] = (petit, ancre)
        return self.cache[cle]


# --- Decor : sol, falaise, chateau ------------------------------------------------------------
class Decor:
    def __init__(self):
        herbe = pygame.image.load(os.path.join(DOSSIER, "herbe.png")).convert_alpha()
        herbe = pygame.transform.scale(herbe, (TUILE_W, TUILE_H))
        masque = pygame.Surface((TUILE_W, TUILE_H), pygame.SRCALPHA)                    # losange, comme map.py
        pygame.draw.polygon(masque, (255, 255, 255), [(TUILE_W // 2, 0), (TUILE_W, TUILE_H // 2),
                                                      (TUILE_W // 2, TUILE_H), (0, TUILE_H // 2)])
        herbe.blit(masque, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        self.herbe = herbe
        self.tuiles = {}
        brut = pygame.image.load(os.path.join(DOSSIER, "chateau.png")).convert_alpha()
        self.chateau = brut.subsurface(brut.get_bounding_rect(100)).copy()               # retire les marges vides
        self.chateaux = {}

    def tuile(self, zoom):
        w, h = math.ceil(TUILE_W * zoom) + 1, math.ceil(TUILE_H * zoom) + 1
        if (w, h) not in self.tuiles:
            if len(self.tuiles) > 40:
                self.tuiles.clear()
            self.tuiles[(w, h)] = pygame.transform.scale(self.herbe, (w, h))
        return self.tuiles[(w, h)]

    def dessiner_sol(self, ecran, cam):
        coins = [(cam.iso(a, b)) for a, b in ((-0.5, -0.5), (NB_TUILES + 0.5, -0.5),
                                              (NB_TUILES + 0.5, NB_TUILES + 0.5), (-0.5, NB_TUILES + 0.5))]
        pygame.draw.polygon(ecran, VERT_SOL, coins)
        if cam.zoom < 0.35:                                       # tres dezoome : pas de texture (trop lent)
            return
        tuile = self.tuile(cam.zoom)
        w, h = tuile.get_size()
        hw, hh = TUILE_W / 2 * cam.zoom, TUILE_H / 2 * cam.zoom
        vus = [cam.inverse(0, 0), cam.inverse(LARGEUR, 0), cam.inverse(0, HAUTEUR), cam.inverse(LARGEUR, HAUTEUR)]
        i0 = max(0, int(min(c[0] for c in vus)) - 2)
        i1 = min(NB_TUILES, int(max(c[0] for c in vus)) + 2)
        j0 = max(0, int(min(c[1] for c in vus)) - 2)
        j1 = min(NB_TUILES, int(max(c[1] for c in vus)) + 2)
        blit = ecran.blit
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                sx = (i - j) * hw + cam.ox
                sy = (i + j) * hh + cam.oy
                if -w < sx < LARGEUR + w and -h < sy < HAUTEUR + h:
                    blit(tuile, (sx - w / 2, sy - h / 2))

    def dessiner_falaise(self, ecran, cam, battlefield):
        cx, cy = battlefield.centre
        for demi, couleur in ((battlefield.demi_zone_interdite, (118, 98, 70)), (2, (96, 90, 84))):
            pts = [cam.iso(cx - demi, cy - demi), cam.iso(cx + demi, cy - demi),
                   cam.iso(cx + demi, cy + demi), cam.iso(cx - demi, cy + demi)]
            pygame.draw.polygon(ecran, couleur, pts)
            pygame.draw.polygon(ecran, (60, 50, 38), pts, 1)

    def dessiner_chateau(self, ecran, cam, chateau):
        largeur = max(8, int(4 * TUILE_W * cam.zoom))               # empreinte 4x4 = 4 tuiles de large en iso
        cle = (largeur // 4)
        if cle not in self.chateaux:
            if len(self.chateaux) > 40:
                self.chateaux.clear()
            f = cle * 4 / self.chateau.get_width()
            self.chateaux[cle] = pygame.transform.smoothscale(
                self.chateau, (max(2, int(self.chateau.get_width() * f)), max(2, int(self.chateau.get_height() * f))))
        img = self.chateaux[cle]
        bx, by = cam.iso(chateau.x + 2, chateau.y + 2)              # coin avant de l'empreinte
        pos = (bx - img.get_width() / 2, by - img.get_height() + 4 * cam.zoom)
        ecran.blit(img, pos)
        return pos, img.get_size()


# --- Dessin des unites ------------------------------------------------------------------------
class Suivi:
    """Memorise la derniere position de chaque unite : sens du regard + petit rebond quand elle marche."""

    def __init__(self):
        self.etat = {}

    def maj(self, u):
        ancien = self.etat.get(u.uid)
        retourne, marche = (ancien[2], False) if ancien else (False, False)
        if ancien:
            dx = (u.x - u.y) - (ancien[0] - ancien[1])             # deplacement horizontal a l'ecran
            if abs(u.x - ancien[0]) + abs(u.y - ancien[1]) > 1e-4:
                marche = True
                if abs(dx) > 1e-4:
                    retourne = dx < 0
        self.etat[u.uid] = (u.x, u.y, retourne)
        return retourne, marche


def nom_sprite(u):
    nom = type(u).__name__
    if nom == "Trebuchet" and u.est_depaquete:
        return "Trebuchet_deploye"
    return nom


def dessiner_unite(ecran, cam, sprites, suivi, u, temps):
    sx, sy = cam.iso(u.x, u.y)
    couleur = ROUGE if u.team == "romain" else BLEU
    retourne, marche = suivi.maj(u)
    if sx < -80 or sx > LARGEUR + 80 or sy < -80 or sy > HAUTEUR + 80:
        return
    rx = 1.414 * u.radius * TUILE_W / 2 * cam.zoom * 1.0           # le cercle de collision devient une ellipse en iso
    ry = 1.414 * u.radius * TUILE_H / 2 * cam.zoom * 1.0
    if cam.zoom * ECHELLE_SPRITES < 0.3:                          # tres loin : un simple point
        pygame.draw.circle(ecran, couleur, (int(sx), int(sy)), 2)
        return
    pygame.draw.ellipse(ecran, couleur, (sx - rx, sy - ry, 2 * rx, 2 * ry), 1 if cam.zoom < 1 else 2)
    if u.is_attacking:
        pygame.draw.ellipse(ecran, (255, 255, 255), (sx - rx - 2, sy - ry - 1, 2 * rx + 4, 2 * ry + 2), 1)
    img, (ax, ay) = sprites.obtenir(nom_sprite(u), cam.zoom, retourne)
    rebond = abs(math.sin(temps * 9 + u.uid)) * 2.5 * cam.zoom if marche else 0
    ecran.blit(img, (sx - ax, sy - ay - rebond))
    if u.hp < u.max_hp and cam.zoom >= 0.5:
        w = max(12, int(img.get_width() * 0.6))
        x, y = int(sx - w / 2), int(sy - ay - rebond - 5)
        pygame.draw.rect(ecran, (0, 0, 0), (x - 1, y - 1, w + 2, 5))
        pygame.draw.rect(ecran, (210, 40, 40), (x, y, w, 3))
        pygame.draw.rect(ecran, (60, 220, 60), (x, y, int(w * max(0, u.hp) / u.max_hp), 3))


def dessiner_barre_chateau(ecran, pos, taille, chateau):
    w = max(40, int(taille[0] * 0.5))
    x, y = int(pos[0] + taille[0] / 2 - w / 2), int(pos[1] - 8)
    pygame.draw.rect(ecran, (0, 0, 0), (x - 1, y - 1, w + 2, 8))
    pygame.draw.rect(ecran, (210, 40, 40), (x, y, w, 6))
    pygame.draw.rect(ecran, (60, 220, 60), (x, y, int(w * max(0, chateau.hp) / chateau.max_hp), 6))


# --- Interface --------------------------------------------------------------------------------
def couleur_ms(valeur, budget=16.7):
    if valeur <= budget * 0.6:
        return (110, 230, 110)
    return (255, 200, 70) if valeur <= budget else (255, 90, 90)


def texte(ecran, police, s, pos, couleur=(235, 235, 235)):
    ecran.blit(police.render(s, True, couleur), pos)


def dessiner_stats(ecran, police, stats, horloge):
    lignes = [
        ("STATS DE LAG (moyenne / max sur 120 images)", (255, 255, 255)),
        (f"FPS : {horloge.get_fps():5.1f}", couleur_ms(1000 / max(horloge.get_fps(), 1))),
        (f"Image (travail) : {stats.moy('travail'):5.1f} / {stats.max('travail'):5.1f} ms",
         couleur_ms(stats.moy("travail"))),
        (f"  Simulation    : {stats.moy('sim'):5.1f} / {stats.max('sim'):5.1f} ms", couleur_ms(stats.moy("sim"))),
        (f"    dont IA     : {stats.moy('ia'):5.1f} / {stats.max('ia'):5.1f} ms", couleur_ms(stats.moy("ia"))),
        (f"    ticks/image : {stats.moy('ticks'):5.1f}   ms/tick : {stats.moy('sim') / max(stats.moy('ticks'), 0.01):5.2f}",
         (235, 235, 235)),
        (f"  Dessin sol    : {stats.moy('sol'):5.1f} / {stats.max('sol'):5.1f} ms", couleur_ms(stats.moy("sol"))),
        (f"  Dessin unites : {stats.moy('unites'):5.1f} / {stats.max('unites'):5.1f} ms", couleur_ms(stats.moy("unites"))),
        (f"  Interface     : {stats.moy('ui'):5.1f} / {stats.max('ui'):5.1f} ms", couleur_ms(stats.moy("ui"))),
        (f"  Flip + attente: {stats.moy('flip'):5.1f} ms", (235, 235, 235)),
        (f"Images > 33 ms : {stats.nb_au_dessus('travail', 33)}", couleur_ms(stats.nb_au_dessus("travail", 33), 3)),
        (f"Retard simulation perdu : {stats.sim_abandonnee:6.1f} s de jeu",
         (255, 90, 90) if stats.sim_abandonnee > 0 else (110, 230, 110)),
    ]
    fond = pygame.Surface((345, 10 + 19 * len(lignes)), pygame.SRCALPHA)
    fond.fill((0, 0, 0, 165))
    x0, y0 = LARGEUR - fond.get_width() - 15, MINI_Y + MINI_TAILLE // 2 + 14
    ecran.blit(fond, (x0, y0))
    for i, (s, c) in enumerate(lignes):
        texte(ecran, police, s, (x0 + 7, y0 + 5 + i * 19), c)


def dessiner_infos_jeu(ecran, police, arbitre, vitesse, pause, cam):
    bf = arbitre.battlefield
    vivants = bf.get_alive_units()
    def n(nom):
        return sum(type(u).__name__ == nom for u in vivants)
    lignes = [f"Temps de jeu : {arbitre.temps:6.1f} s   Vitesse x{vitesse}" + ("   [PAUSE]" if pause else ""),
              f"Legionnaires {n('Legionnaire'):3d}   Trebuchets {n('Trebuchet'):2d}",
              f"Cataphracts  {n('UniteCataphract'):3d}   Archers    {n('UniteArchers'):2d}",
              f"Zoom x{cam.zoom:.2f}"]
    if bf.castle is not None:
        lignes.append(f"Chateau : {int(bf.castle.hp)} / {bf.castle.max_hp} PV")
    if arbitre.resultat is not None:
        lignes.append(f"FIN DE PARTIE : {arbitre.resultat.upper()}")
    fond = pygame.Surface((350, 10 + 20 * len(lignes)), pygame.SRCALPHA)
    fond.fill((0, 0, 0, 165))
    y0 = HAUTEUR - fond.get_height() - 8
    ecran.blit(fond, (8, y0))
    for i, s in enumerate(lignes):
        gagne = arbitre.resultat is not None and i == len(lignes) - 1
        texte(ecran, police, s, (15, y0 + 5 + i * 20), (255, 220, 80) if gagne else (235, 235, 235))


def mini_coord(x, y):
    return (MINI_X + MINI_TAILLE / 2 + (x - y) * MINI_TAILLE / (2 * NB_TUILES),
            MINI_Y + (x + y) * MINI_TAILLE / (2 * NB_TUILES) / 2)


def dessiner_minimap(ecran, cam, battlefield):
    haut = MINI_TAILLE / 2
    fond = [mini_coord(0, 0), mini_coord(NB_TUILES, 0), mini_coord(NB_TUILES, NB_TUILES), mini_coord(0, NB_TUILES)]
    pygame.draw.polygon(ecran, (30, 60, 25), fond)
    cx, cy = battlefield.centre
    pygame.draw.polygon(ecran, (230, 200, 90), [mini_coord(cx - 3, cy - 3), mini_coord(cx + 3, cy - 3),
                                                mini_coord(cx + 3, cy + 3), mini_coord(cx - 3, cy + 3)])
    for u in battlefield.get_alive_units():
        if getattr(u, "est_batiment", False):
            continue
        pygame.draw.circle(ecran, ROUGE if u.team == "romain" else BLEU, [int(c) for c in mini_coord(u.x, u.y)], 1)
    vue = [cam.inverse(0, 0), cam.inverse(LARGEUR, 0), cam.inverse(LARGEUR, HAUTEUR), cam.inverse(0, HAUTEUR)]
    pygame.draw.polygon(ecran, (255, 255, 255), [mini_coord(x, y) for x, y in vue], 1)
    pygame.draw.polygon(ecran, (200, 200, 200), fond, 1)


def clic_minimap(pos):
    mx, my = pos
    if not (MINI_X <= mx <= MINI_X + MINI_TAILLE and MINI_Y <= my <= MINI_Y + MINI_TAILLE / 2):
        return None
    u = (mx - MINI_X - MINI_TAILLE / 2) * 2 * NB_TUILES / MINI_TAILLE   # x - y
    v = (my - MINI_Y) * 4 * NB_TUILES / MINI_TAILLE                      # x + y
    return (u + v) / 2, (v - u) / 2


AIDE = ("ZQSD/fleches/glisser : deplacer   Molette : zoom   Clic minimap : aller   C : chateau   "
        "ESPACE : pause   PgUp/PgDn : vitesse   F3 : stats   F1 : aide   ECHAP : quitter")


# --- Boucle principale ------------------------------------------------------------------------
def main(max_images=None):
    pygame.init()
    ecran = pygame.display.set_mode((LARGEUR, HAUTEUR))
    pygame.display.set_caption("Affichage temporaire - Carrhae (iso)")
    police = pygame.font.SysFont("consolas", 15)
    horloge = pygame.time.Clock()

    decor, sprites, suivi, cam, stats = Decor(), Sprites(), Suivi(), Camera(), Stats()

    battlefield = Battlefield()
    creer_carrhae(battlefield)
    ia_r, ia_p = IAChronometree(MajorBedlam("romain")), IAChronometree(MajorBedlam("parthe"))
    arbitre = Arbirtre(battlefield, ia_r, ia_p)

    indice_vitesse, pause, a_simuler = 1, False, 0.0
    afficher_stats, afficher_aide, glisse = True, True, False
    images, continuer = 0, True
    horloge.tick(60)

    while continuer:
        debut_image = perf_counter()
        dt_reel = min(horloge.get_time() / 1000, 0.1)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                continuer = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    continuer = False
                elif ev.key == pygame.K_SPACE:
                    pause = not pause
                elif ev.key == pygame.K_PAGEUP:
                    indice_vitesse = min(indice_vitesse + 1, len(VITESSES) - 1)
                elif ev.key == pygame.K_PAGEDOWN:
                    indice_vitesse = max(indice_vitesse - 1, 0)
                elif ev.key == pygame.K_c:
                    cam.centrer_sur(*battlefield.centre)
                elif ev.key == pygame.K_F3:
                    afficher_stats = not afficher_stats
                elif ev.key == pygame.K_F1:
                    afficher_aide = not afficher_aide
            elif ev.type == pygame.MOUSEWHEEL:
                cam.zoomer(1.12 ** ev.y, *pygame.mouse.get_pos())
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                cible = clic_minimap(ev.pos)
                if cible is not None:
                    cam.centrer_sur(*cible)
                else:
                    glisse = True
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                glisse = False
            elif ev.type == pygame.MOUSEMOTION and glisse:
                cam.ox += ev.rel[0]
                cam.oy += ev.rel[1]

        touches = pygame.key.get_pressed()
        v = VITESSE_CAMERA * dt_reel
        if touches[pygame.K_LEFT] or touches[pygame.K_q]:
            cam.ox += v
        if touches[pygame.K_RIGHT] or touches[pygame.K_d]:
            cam.ox -= v
        if touches[pygame.K_UP] or touches[pygame.K_z]:
            cam.oy += v
        if touches[pygame.K_DOWN] or touches[pygame.K_s]:
            cam.oy -= v

        # --- simulation ---
        vitesse = VITESSES[indice_vitesse]
        ticks, ia_ms = 0, 0.0
        ia_r.cumul_ms = ia_p.cumul_ms = 0.0
        t0 = perf_counter()
        if not pause and arbitre.resultat is None:
            a_simuler += dt_reel * vitesse
            while a_simuler >= DT and arbitre.resultat is None:
                arbitre.update(DT)
                a_simuler -= DT
                ticks += 1
                if (perf_counter() - t0) * 1000 > BUDGET_SIM_MS:
                    stats.sim_abandonnee += a_simuler
                    a_simuler = 0.0
                    break
        sim_ms = (perf_counter() - t0) * 1000
        ia_ms = ia_r.cumul_ms + ia_p.cumul_ms

        # --- dessin ---
        t1 = perf_counter()
        ecran.fill((15, 20, 15))
        decor.dessiner_sol(ecran, cam)
        t2 = perf_counter()
        decor.dessiner_falaise(ecran, cam, battlefield)
        objets = [(u.x + u.y, 1, u) for u in battlefield.get_alive_units() if not getattr(u, "est_batiment", False)]
        chateau = battlefield.castle
        if chateau is not None and chateau.is_alive:
            objets.append((chateau.x + chateau.y + 2, 0, chateau))
        objets.sort(key=lambda o: (o[0], o[1]))                      # tri en profondeur : fond -> avant
        temps_anim = pygame.time.get_ticks() / 1000
        for _, genre, o in objets:
            if genre == 0:
                pos, taille = decor.dessiner_chateau(ecran, cam, o)
                dessiner_barre_chateau(ecran, pos, taille, o)
            else:
                dessiner_unite(ecran, cam, sprites, suivi, o, temps_anim)
        t3 = perf_counter()
        dessiner_minimap(ecran, cam, battlefield)
        dessiner_infos_jeu(ecran, police, arbitre, vitesse, pause, cam)
        if afficher_stats:
            dessiner_stats(ecran, police, stats, horloge)
        if afficher_aide:
            fond = pygame.Surface((LARGEUR, 20), pygame.SRCALPHA)
            fond.fill((0, 0, 0, 150))
            ecran.blit(fond, (0, HAUTEUR - 20))
            texte(ecran, police, AIDE, (8, HAUTEUR - 18), (200, 200, 120))
        t4 = perf_counter()
        travail = (t4 - debut_image) * 1000
        pygame.display.flip()
        t5 = perf_counter()
        horloge.tick(60)
        t6 = perf_counter()

        stats.ajouter("travail", travail + (t5 - t4) * 1000)
        stats.ajouter("sim", sim_ms)
        stats.ajouter("ia", ia_ms)
        stats.ajouter("ticks", ticks)
        stats.ajouter("sol", (t2 - t1) * 1000)
        stats.ajouter("unites", (t3 - t2) * 1000)
        stats.ajouter("ui", (t4 - t3) * 1000)
        stats.ajouter("flip", (t6 - t4) * 1000)

        images += 1
        if max_images is not None and images >= max_images:
            break
    pygame.quit()
    return arbitre


if __name__ == "__main__":
    main()
