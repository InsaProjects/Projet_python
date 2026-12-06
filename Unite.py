# classe abstraite

from math import hypot


class Unite:
    """ def __init__(self, x: float, y: float, vie: int, degat: int, type_degat: str, reload: float, melee_armor: int, piercing_armor: int, portee: int, speed: float, taille: float):
        self.vie = vie
        self.degat = degat
        self.type_degat = type_degat
        self.reload = reload
        self.melee_armor = melee_armor
        self.piercing_armor = piercing_armor
        self.portee = portee
        self.speed = speed
        self.taille = taille
        self.x = x
        self.y = y
        self.cooldown = 0.0
        self.alive = True """  # Nouvelle version de l'init selon les nouveaux paramètres de Unite

    def __init__(
        self,
        uid,
        team,
        x,
        y,
        hp,
        max_hp,
        attack,
        attack_type,
        reload_time,
        melee_armor,
        piercing_armor,
        range,
        speed,
        radius,
        attack_duration=1.0,
        min_range=0.0
    ):
        self.uid = uid
        self.team = team
        self.x = x
        self.y = y
        self.hp = hp
        self.max_hp = max_hp
        self.attack = attack
        self.attack_type = attack_type
        self.reload_time = reload_time
        self.melee_armor = melee_armor
        self.piercing_armor = piercing_armor
        self.range = range
        self.speed = speed
        self.radius = radius
        self.attack_duration = attack_duration
        self.min_range = min_range
        # Etat de l'unité
        self.is_attacking = False
        self.attack_timer = 0.0
        self.attack_type_en_cours = None
        self.bonus_en_cours = 0
        self.battlefield = None  # rempli par Battlefield.ajouter_unite
        self.is_alive = True
        self.cooldown = 0.0
        self.target = None
        self.destination = None  # destination tuple (x, y) vers laquelle l'unité se déplace

    def distance(self, cible) -> float:  # Retourne la distance entre self et cible
        return ((self.x - cible.x) ** 2 + (self.y - cible.y) ** 2) ** 0.5

    def est_a_portee(self, cible) -> bool:
        d = self.distance_bord(cible)
        if self.range <= 0:  # corps à corps : il faut être au contact
            return d <= 0.15
        return self.min_range <= d <= self.range

    def mourir(self):
        self.is_alive = False
        self.hp = 0
        self.destination = None
        self.target = None
        self.is_attacking = False
        self.attack_timer = 0.0

    def take_damage(self, attack, attack_type, bonus=0):
        if not self.is_alive:
            return 0
        if attack_type == "melee":
            armure = self.melee_armor
        elif attack_type == "piercing":
            armure = self.piercing_armor
        else:
            raise ValueError("Type d'attaque invalide")

        damage = max(1, attack - armure + bonus)
        self.hp = max(0, self.hp - damage)
        if self.hp == 0:
            self.mourir()
        return damage

    def peut_attaquer(self, cible) -> bool:
        return (
            self.is_alive
            and cible is not None
            and cible.is_alive
            and not self.is_attacking
            and self.cooldown <= 0
            and self.est_a_portee(cible)
        )

    def distance_point(self, x: float, y: float) -> float:  # Distance entre le centre de self et le point (x, y)
        return hypot(x - self.x, y - self.y)

    def distance_bord(self, cible) -> float:  # Distance bord a bord (0 = les deux cercles se touchent)
        return self.distance(cible) - self.radius - cible.radius

    def calculer_pas(self, cible_x: float, cible_y: float, dt: float):  # Deplacement (dx, dy) voulu pendant dt, sans collisions
        distance = self.distance_point(cible_x, cible_y)
        pas = self.speed * dt
        if distance == 0 or pas <= 0:
            return 0.0, 0.0
        if distance <= pas:  # on arrive pile sur la cible sans la depasser
            return cible_x - self.x, cible_y - self.y
        facteur = pas / distance
        return (cible_x - self.x) * facteur, (cible_y - self.y) * facteur

    def update_cooldown(self, dt):
        if self.cooldown > 0:
            self.cooldown = max(0, self.cooldown - dt)

    def update_attack_timer(self, dt):
        if self.is_attacking:
            self.attack_timer -= dt
            if self.attack_timer <= 0:
                self.finir_attaque()

    def update(self, dt):  # renvoie le pas (dx, dy) demandé, ou None si l'unité ne bouge pas
        if not self.is_alive:
            return None
        self.update_cooldown(dt)
        if self.is_attacking:
            self.update_attack_timer(dt)
            return None  # bloquée pendant l'animation
        if self.destination is None:
            return None

        cible_x, cible_y = self.destination
        return self.calculer_pas(cible_x, cible_y, dt)

    def attaquer(self, cible, type_attaque: str = None, bonus: int = 0) -> bool:
        # Lance l'attaque. Les dégâts tombent à la FIN de l'animation.
        if not self.peut_attaquer(cible):
            return False
        self.is_attacking = True
        self.attack_timer = self.attack_duration
        self.target = cible
        self.attack_type_en_cours = type_attaque or self.attack_type
        self.bonus_en_cours = bonus
        self.cooldown = self.reload_time  # reload = temps entre le DÉBUT de 2 attaques
        return True

    def appliquer_attaque(self, cible):  # redéfinie par les sous-classes (trample, trébuchet)
        cible.take_damage(self.attack, self.attack_type_en_cours, self.bonus_en_cours)

    def finir_attaque(self):
        cible = self.target
        self.is_attacking = False
        self.attack_timer = 0.0
        self.target = None
        if cible is not None and cible.is_alive:  # cible morte entre-temps : attaque perdue
            self.appliquer_attaque(cible)
