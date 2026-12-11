"""IA romaine Crassus : défense en formation et protection des trébuchets.

Interface compatible avec l'arbitre du projet :
    Crassus().decider(unites_vivantes) -> liste d'ordres

Cette IA est autonome et n'est pas importée par Game.py.
"""

from math import hypot, ceil, sqrt


class Crassus:
    """Général romain privilégiant la protection de l'artillerie.

    Principes tactiques implémentés :
    - trébuchets maintenus derrière l'écran de légionnaires ;
    - écran large qui tient une ligne au lieu de poursuivre la cavalerie ;
    - formation serrée sous une menace immédiate d'archers ;
    - formation espacée lorsque les cataphractaires approchent ;
    - repli collectif conservant la géométrie de la formation ;
    - légionnaires périphériques envoyés couvrir les accès aux trébuchets
      lorsqu'un cataphractaire atteint la zone arrière.
    """

    def __init__(self, team="romain"):
        self.team = team
        self._dernier_mode = None

    def decider(self, unites):
        allies = [u for u in unites
                  if u.team == self.team and not self._est_batiment(u)]
        ennemis = [u for u in unites
                   if u.team != self.team and not self._est_batiment(u)]
        batiments_ennemis = [u for u in unites
                             if u.team != self.team and self._est_batiment(u)]

        if not allies:
            return []

        trebs = [u for u in allies if self._est_trebuchet(u)]
        legionnaires = [u for u in allies if u not in trebs]
        chateau = batiments_ennemis[0] if batiments_ennemis else None

        cataphractaires = [u for u in ennemis if self._est_cataphractaire(u)]
        archers = [u for u in ennemis if self._est_archer(u)]

        centre_allies = self._centre(allies)
        if chateau is not None:
            avant = self._vecteur_unitaire(
                chateau.x - centre_allies[0],
                chateau.y - centre_allies[1]
            )
        elif ennemis:
            centre_ennemis = self._centre(ennemis)
            avant = self._vecteur_unitaire(
                centre_ennemis[0] - centre_allies[0],
                centre_ennemis[1] - centre_allies[1]
            )
        else:
            avant = (1.0, 0.0)

        cote = (-avant[1], avant[0])

        pression_cavalerie = self._cavalerie_proche(
            cataphractaires, legionnaires, trebs
        )
        pression_archers = self._archers_menaçants(
            archers, legionnaires, trebs
        )
        repli = self._cavalerie_dans_zone_arriere(cataphractaires, trebs)

        # Tant que des unités ennemies mobiles subsistent, les trébuchets
        # restent à l'arrière. Une fois la menace éliminée, ils avancent
        # jusqu'à une position permettant de tirer sur le château.
        if repli:
            recul_artillerie = 24.5
        elif ennemis:
            recul_artillerie = 22.0
        else:
            recul_artillerie = 18.0

        if trebs and chateau is not None:
            centre_artillerie = (
                chateau.x - avant[0] * recul_artillerie,
                chateau.y - avant[1] * recul_artillerie,
            )
        elif trebs:
            centre_artillerie = self._centre(trebs)
        else:
            centre_artillerie = centre_allies

        # L'écran est placé devant les trébuchets, dans la direction de
        # l'ennemi. Le déplacement de son ancre avec l'artillerie permet
        # un repli collectif sans déformer la ligne.
        ancre_ecran = (
            centre_artillerie[0] + avant[0] * 3.8,
            centre_artillerie[1] + avant[1] * 3.8,
        )

        if pression_cavalerie:
            mode = "espacé"
        elif pression_archers:
            mode = "serré"
        else:
            mode = "écran"
        self._dernier_mode = mode

        emplacements = self._emplacements_ecran(
            len(legionnaires), ancre_ecran, avant, cote, mode
        )
        affectations = self._affecter(legionnaires, emplacements, avant, cote)

        # Si la cavalerie atteint l'artillerie, quelques soldats des ailes
        # couvrent directement ses flancs. Ils ne poursuivent pas les cavaliers.
        if repli and trebs and legionnaires:
            gardes = sorted(
                legionnaires,
                key=lambda u: abs(
                    (u.x - centre_allies[0]) * cote[0]
                    + (u.y - centre_allies[1]) * cote[1]
                ),
                reverse=True
            )[:min(4, len(legionnaires))]
            for i, garde in enumerate(gardes):
                signe = -1 if i % 2 == 0 else 1
                rang = i // 2
                affectations[garde.uid] = (
                    centre_artillerie[0] + avant[0] * (1.1 + 0.35 * rang)
                    + cote[0] * signe * (1.25 + 0.45 * rang),
                    centre_artillerie[1] + avant[1] * (1.1 + 0.35 * rang)
                    + cote[1] * signe * (1.25 + 0.45 * rang),
                )

        ordres = []

        # Les légionnaires tiennent leur emplacement. Ils n'attaquent que
        # lorsqu'un ennemi est déjà à portée : pas de poursuite individuelle.
        for unite in legionnaires:
            if not unite.is_alive or unite.is_attacking:
                continue

            cible = self._cible_a_portee(unite, cataphractaires, archers)
            if cible is not None:
                ordres.append({
                    "type": "attack",
                    "unit_id": unite.uid,
                    "target_id": cible.uid,
                })
                continue

            destination = affectations.get(unite.uid)
            if destination is not None:
                ordre = self._ordre_position(unite, destination, tolerance=0.35)
                if ordre is not None:
                    ordres.append(ordre)

        # Artillerie : position arrière, déploiement, puis tir sur le château.
        if trebs:
            pas_lateral = 1.6
            offsets = [
                (i - (len(trebs) - 1) / 2) * pas_lateral
                for i in range(len(trebs))
            ]
            for trebuchet, offset in zip(sorted(trebs, key=lambda u: u.uid), offsets):
                if not trebuchet.is_alive or trebuchet.is_attacking:
                    continue

                destination = (
                    centre_artillerie[0] + cote[0] * offset,
                    centre_artillerie[1] + cote[1] * offset,
                )
                ordre = self._ordre_position(trebuchet, destination, tolerance=0.65)
                if ordre is not None:
                    ordres.append(ordre)
                    continue

                if not trebuchet.est_depaquete:
                    if not trebuchet.en_transition():
                        ordres.append({"type": "deploy", "unit_id": trebuchet.uid})
                    continue

                cible_tir = None
                if chateau is not None and trebuchet.est_a_portee(chateau):
                    cible_tir = chateau
                else:
                    menaces = cataphractaires + archers
                    a_portee = [e for e in menaces if trebuchet.est_a_portee(e)]
                    if a_portee:
                        cible_tir = min(a_portee, key=trebuchet.distance_bord)

                if cible_tir is not None:
                    ordres.append({
                        "type": "attack",
                        "unit_id": trebuchet.uid,
                        "target_id": cible_tir.uid,
                    })

        return ordres

    @staticmethod
    def _est_batiment(unite):
        return getattr(unite, "est_batiment", False)

    @staticmethod
    def _est_trebuchet(unite):
        return hasattr(unite, "deplier") and hasattr(unite, "replier")

    @staticmethod
    def _est_cataphractaire(unite):
        nom = type(unite).__name__.lower()
        return "cataphract" in nom or (
            getattr(unite, "attack_type", None) == "melee"
            and getattr(unite, "range", 0) <= 0
        )

    @staticmethod
    def _est_archer(unite):
        nom = type(unite).__name__.lower()
        return "archer" in nom or (
            getattr(unite, "attack_type", None) == "piercing"
            and getattr(unite, "range", 0) > 0
        )

    @staticmethod
    def _centre(unites):
        return (
            sum(u.x for u in unites) / len(unites),
            sum(u.y for u in unites) / len(unites),
        )

    @staticmethod
    def _vecteur_unitaire(dx, dy):
        norme = hypot(dx, dy)
        if norme == 0:
            return (1.0, 0.0)
        return (dx / norme, dy / norme)

    @staticmethod
    def _projection(x, y, axe):
        return x * axe[0] + y * axe[1]

    @staticmethod
    def _distance(a, b):
        return hypot(a.x - b.x, a.y - b.y)

    def _cavalerie_proche(self, cavalerie, legionnaires, trebs):
        if not cavalerie:
            return False
        ligne = legionnaires + trebs
        return any(
            self._distance(c, u) - c.radius - u.radius <= 7.0
            for c in cavalerie for u in ligne
        )

    def _archers_menaçants(self, archers, legionnaires, trebs):
        if not archers:
            return False
        protegés = legionnaires + trebs
        for archer in archers:
            if archer.is_attacking and getattr(archer, "target", None) is not None:
                if archer.target.team == self.team:
                    return True
            if any(
                self._distance(archer, u) - archer.radius - u.radius <= 9.5
                for u in protegés
            ):
                return True
        return False

    def _cavalerie_dans_zone_arriere(self, cavalerie, trebs):
        if not cavalerie or not trebs:
            return False
        return any(
            self._distance(c, t) - c.radius - t.radius <= 5.0
            for c in cavalerie for t in trebs
        )

    def _emplacements_ecran(self, nombre, ancre, avant, cote, mode):
        if nombre <= 0:
            return []

        emplacements = []
        if mode == "serré":
            colonnes = ceil(sqrt(nombre))
            rangees = ceil(nombre / colonnes)
            espacement = 0.41  # permet au mur de boucliers de se former
            profondeur = 0.41
        else:
            colonnes = ceil(nombre / 2)
            rangees = ceil(nombre / colonnes)
            espacement = 1.0 if mode == "espacé" else 0.76
            profondeur = 0.9 if mode == "espacé" else 0.72

        for rang in range(rangees):
            for colonne in range(colonnes):
                if len(emplacements) >= nombre:
                    break
                lateral = (colonne - (colonnes - 1) / 2) * espacement
                profondeur_locale = (rang - (rangees - 1) / 2) * profondeur
                emplacements.append((
                    ancre[0] + cote[0] * lateral - avant[0] * profondeur_locale,
                    ancre[1] + cote[1] * lateral - avant[1] * profondeur_locale,
                ))
        return emplacements

    def _affecter(self, unites, emplacements, avant, cote):
        if not unites or not emplacements:
            return {}
        unites_triees = sorted(
            unites,
            key=lambda u: (
                self._projection(u.x, u.y, cote),
                self._projection(u.x, u.y, avant),
                u.uid,
            )
        )
        emplacements_tries = sorted(
            emplacements,
            key=lambda p: (
                self._projection(p[0], p[1], cote),
                self._projection(p[0], p[1], avant),
            )
        )
        return {
            unite.uid: position
            for unite, position in zip(unites_triees, emplacements_tries)
        }

    @staticmethod
    def _ordre_position(unite, destination, tolerance):
        distance = hypot(destination[0] - unite.x, destination[1] - unite.y)
        if distance > tolerance:
            ancienne = unite.destination
            if ancienne is None or hypot(
                destination[0] - ancienne[0], destination[1] - ancienne[1]
            ) > 0.25:
                return {
                    "type": "move",
                    "unit_id": unite.uid,
                    "destination": destination,
                }
        elif unite.destination is not None:
            return {"type": "stop", "unit_id": unite.uid}
        return None

    @staticmethod
    def _cible_a_portee(unite, cataphractaires, archers):
        cibles = cataphractaires + archers
        a_portee = [c for c in cibles if unite.est_a_portee(c)]
        if not a_portee:
            return None
        # La priorité va aux cataphractaires qui représentent la menace directe.
        return min(
            a_portee,
            key=lambda c: (
                0 if Crassus._est_cataphractaire(c) else 1,
                unite.distance_bord(c),
            ),
        )
