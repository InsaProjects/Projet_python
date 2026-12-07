import random
from Unite import Unite

'''class UniteRomaine(Unite):

    def __init__(
        self,
        x: float,
        y: float,
        vie: int,
        degat: int,
        type_degat: str,
        reload: float,
        melee_armor: int,
        piercing_armor: int,
        portee: int,
        speed: float,
        taille: float,
    ):
        super().__init__(
            x,
            y,
            vie,
            degat,
            type_degat,
            reload,
            melee_armor,
            piercing_armor,
            portee,
            speed,
            taille,
        )
    '''  # Nouvelle version de l'init selon les nouveaux paramètres de Unite


class Legionnaire(Unite):

    def __init__(self, uid: int, x: float, y: float):
        super().__init__(
            uid=uid,
            team="romain",
            x=x,
            y=y,
            hp=75,
            max_hp=75,
            attack=16,
            attack_type="melee",
            reload_time=2.0,
            melee_armor=6,
            piercing_armor=6,
            range=0,
            speed=1.06,
            radius=0.20,
            attack_duration=1.26,
        )
        self.mur_de_boucliers_actif = False

    def basculer_mur_de_boucliers(self, actif: bool):
        if actif and not self.mur_de_boucliers_actif:
            self.piercing_armor += 6
            self.mur_de_boucliers_actif = True
        elif not actif and self.mur_de_boucliers_actif:
            self.piercing_armor -= 6
            self.mur_de_boucliers_actif = False


def mettre_a_jour_shield_wall(legionnaires):  # appelée à chaque tick par l'arbitre
    vivants = [l for l in legionnaires if l.is_alive]
    for l in vivants:
        voisins = 0
        for autre in vivants:
            if autre is not l and l.distance(autre) <= 0.42:
                voisins += 1
        l.basculer_mur_de_boucliers(voisins >= 4)


class Trebuchet(Unite):

    def __init__(self, uid: int, x: float, y: float):
        super().__init__(
            uid=uid,
            team="romain",
            x=x,
            y=y,
            hp=150,
            max_hp=150,
            attack=200,
            attack_type="piercing",
            reload_time=10.0,
            melee_armor=2,
            piercing_armor=8,
            range=16,
            speed=0.8,
            radius=0.50,
            attack_duration=1.0,
            min_range=4,
        )
        self.bonus_batiments = 250
        self.temps_depaquetage = 11.0
        self.temps_restant_depaquetage = 0.0
        self.est_depaquete = False
        self.precision_chateau = 0.8
        self.precision_unites = 0.15

    def en_transition(self) -> bool:  # en train de se plier ou de se déplier
        return self.temps_restant_depaquetage > 0

    def deplier(self):
        if not self.est_depaquete and not self.en_transition():
            self.destination = None
            self.temps_restant_depaquetage = self.temps_depaquetage

    def replier(self):  # prend aussi 11 s
        if self.est_depaquete and not self.en_transition() and not self.is_attacking:
            self.temps_restant_depaquetage = self.temps_depaquetage

    def update(self, dt):
        if not self.is_alive:
            return None
        if self.en_transition():
            self.update_cooldown(dt)
            self.temps_restant_depaquetage = max(0, self.temps_restant_depaquetage - dt)
            if self.temps_restant_depaquetage == 0:
                self.est_depaquete = not self.est_depaquete  # déplié <-> replié
            return None
        pas = super().update(dt)  # cooldown + chrono d'attaque + calcul du pas
        if self.est_depaquete:
            return None  # déplié : ne bouge pas
        return pas

    def peut_attaquer(self, cible) -> bool:
        return self.est_depaquete and not self.en_transition() and super().peut_attaquer(cible)
