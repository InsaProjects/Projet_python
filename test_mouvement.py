from Battlefield import Battlefield
from UniteRomaine import Legionnaire
from placement import placer_armees

DT = 0.05

def avancer(bf, secondes):
    for _ in range(round(secondes / DT)):
        for u in bf.get_alive_units():
            pas = u.update(DT)
            if pas is not None:
                bf.deplacer_unite(u, *pas)

# 1. Vitesse
bf = Battlefield(); l = Legionnaire(1, 10, 10); bf.ajouter_unite(l)
l.destination = (30, 10); avancer(bf, 1.0)
assert abs(l.x - (10 + l.speed)) < 0.01, "mauvaise vitesse"

# 2. Collision : deux unites face a face ne se chevauchent jamais
bf = Battlefield(); a = Legionnaire(1, 10, 10); b = Legionnaire(2, 14, 10)
bf.ajouter_unite(a); bf.ajouter_unite(b)
a.destination = (14, 10); b.destination = (10, 10)
for _ in range(100):
    avancer(bf, DT)
    assert a.distance(b) >= a.radius + b.radius - 1e-9, "chevauchement"

# 3. Bord de carte
bf = Battlefield(); l = Legionnaire(1, 1, 10); bf.ajouter_unite(l)
l.destination = (-20, 10); avancer(bf, 3)
assert l.x >= l.radius, "sortie de carte"

# 4. Chateau + falaise infranchissables
bf = Battlefield(); l = Legionnaire(1, 50, 60); bf.ajouter_unite(l)
l.destination = (70, 60); avancer(bf, 25)
assert not bf.touche_obstacle(l.x, l.y, l.radius) and l.x < 57, "traverse le chateau"

# 5. Une unite morte ne bloque plus
bf = Battlefield(); a = Legionnaire(1, 10, 10); mort = Legionnaire(2, 12, 10)
bf.ajouter_unite(a); bf.ajouter_unite(mort); mort.take_damage(9999, "melee")
a.destination = (14, 10); avancer(bf, 5)
assert a.x > 13.9, "bloque par un mort"

# 6. Placement de depart sans chevauchement
bf = Battlefield(); placer_armees(bf, 60, 3, 20, 20, "W")
us = bf.get_alive_units(); assert len(us) == 103
for i, u in enumerate(us):
    for v in us[i + 1:]:
        assert u.distance(v) >= u.radius + v.radius - 1e-9, "placement qui se chevauche"
print("Mouvement OK")
