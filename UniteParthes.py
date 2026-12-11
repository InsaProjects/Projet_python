from Unite import Unite


class UniteCataphract(Unite):
    def __init__(self, uid: int, x: float, y: float):
        super().__init__(
            uid=uid,
            team="parthe",
            x=x,
            y=y,
            hp=150,
            max_hp=150,
            attack=14,
            attack_type="melee",
            reload_time=1.7,
            melee_armor=5,
            piercing_armor=5,
            range=0,
            speed=1.35,
            radius=0.25,
            attack_duration=1.36,
        )
        self.trample_damage_zone = 0.5

<<<<<<< HEAD
    """def trample_attack(self, cibles_alentour: list):
=======
    def appliquer_attaque(self, cible):  # appelée à la fin de l'animation d'attaque
        super().appliquer_attaque(cible)  # la cible principale
        if self.battlefield is not None:
            autres = [u for u in self.battlefield.get_alive_units() if u is not cible and u.team != self.team]
            self.trample_attack(autres)  # les ennemis autour

    def trample_attack(self, cibles_alentour: list):
>>>>>>> cfc5842da92681862f64b128ac0cddff23e97645
        if not self.is_alive or self.cooldown > 0:
            return 0
        nb_touches = 0
        for cible in cibles_alentour:
            if not cible.is_alive:
                continue

            dist = self.distance(cible)
            portee = self.radius + cible.radius + self.trample_damage_zone

            if dist <= portee:
                cible.take_damage(self.attack, "melee", bonus=4)
                nb_touches += 1

        if nb_touches > 0:
            self.cooldown = self.reload_time
        return nb_touches"""

    
    def appliquer_attaque(self, cible):  # appelée à la FIN de l'animation (Unite.finir_attaque)
        cible.take_damage(self.attack, "melee")
        if self.battlefield is None:
            return
        for u in self.battlefield.get_alive_units():  # trample : tout ennemi à <= 0.75 du centre
            if u is cible or u.team == self.team or getattr(u, "est_batiment", False):
                continue
            if self.distance(u) <= self.radius + self.trample_damage_zone:
                u.take_damage(self.attack, "melee")


class UniteArchers(Unite):
    def __init__(self, uid: int, x: float, y: float):
        super().__init__(
            uid=uid,
            team="parthe",
            x=x,
            y=y,
            hp=80,
            max_hp=80,
            attack=12,
            attack_type="piercing",
            reload_time=1.8,
            melee_armor=5,
            piercing_armor=6,
            range=8,
            speed=1.44,
            radius=0.25,
            attack_duration=1.17,
        )
