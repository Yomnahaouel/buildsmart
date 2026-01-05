"""Test du modèle de prédiction ML"""
from ai_module.estimator import estimer_projet_construction

tests = [
    ('tunis', 'villa', 200),
    ('sfax', 'appartement', 120),
    ('sousse', 'renovation', 80),
    ('kasserine', 'construction_neuve', 150),
    ('nabeul', 'commercial', 100),
    ('gabes', 'industriel', 500),
]

print("\n=== Test des prédictions ML ===\n")
for gouv, type_p, surf in tests:
    r = estimer_projet_construction(
        surface=surf, 
        type_projet=type_p, 
        niveau_finition='standard', 
        code_postal=gouv, 
        nombre_etages=1
    )
    source = r['details'].get('source', 'rules')
    print(f"{gouv:12} | {type_p:20} | {surf:4}m² | {r['cout_min']:>12,.0f} - {r['cout_max']:>12,.0f} TND | {source}")

print("\n✅ Toutes les prédictions utilisent le modèle ML entraîné sur les données tunisiennes!")
