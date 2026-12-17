"""Fictional demo village near Bahraich, Uttar Pradesh. No real people.

Ages are stored relative to a seed date, so the demo always has babies inside the
42-day window: call build_babies(today) when seeding.
"""

VILLAGE = {"id": "V1", "name": "Rampur (demo)", "district": "Bahraich", "lat": 27.574, "lon": 81.596}

WORKERS = [
    {"id": "A1", "name": "Meena (ASHA)", "role": "ASHA", "village": "V1"},
    {"id": "N1", "name": "Kavita (ANM)", "role": "ANM", "village": "V1"},
]

# (baby_name, mother_name, age_days, birth_weight_g, preterm, house_type, dlat, dlon)
_ROWS = [
    ("Sunita ki beti", "Sunita", 9, 1800, True, "kachha", 0.004, -0.003),
    ("Pooja ka beta", "Pooja", 3, 2300, False, "kachha", -0.006, 0.005),
    ("Rekha ki beti", "Rekha", 12, 1450, True, "kachha", 0.009, 0.007),
    ("Anita ka beta", "Anita", 20, 2900, False, "pucca", -0.002, -0.009),
    ("Shabnam ki beti", "Shabnam", 5, 2100, False, "kachha", 0.011, -0.006),
    ("Geeta ka beta", "Geeta", 30, 3100, False, "pucca", -0.010, 0.002),
    ("Radha ki beti", "Radha", 16, 2450, False, "kachha", 0.003, 0.012),
    ("Nazia ka beta", "Nazia", 7, 1950, True, "pucca", -0.008, -0.004),
    ("Lakshmi ki beti", "Lakshmi", 25, 2700, False, "kachha", 0.014, 0.003),
    ("Kiran ka beta", "Kiran", 2, 2600, False, "pucca", -0.004, 0.010),
    ("Savita ki beti", "Savita", 38, 2200, False, "kachha", 0.006, -0.012),
    ("Meera ka beta", "Meera", 10, 2050, False, "kachha", -0.012, -0.008),
    ("Farzana ki beti", "Farzana", 14, 1700, True, "kachha", 0.010, 0.010),
    ("Usha ka beta", "Usha", 22, 3300, False, "pucca", -0.001, 0.006),
    ("Kamla ki beti", "Kamla", 4, 2800, False, "kachha", 0.007, -0.010),
    ("Neha ka beta", "Neha", 33, 2500, False, "pucca", -0.014, 0.008),
    ("Rani ki beti", "Rani", 8, 2350, False, "kachha", 0.002, 0.004),
    ("Saroj ka beta", "Saroj", 18, 1900, True, "kachha", -0.007, 0.013),
    ("Babli ki beti", "Babli", 27, 3000, False, "pucca", 0.012, -0.001),
    ("Asha ka beta", "Asha", 6, 2650, False, "pucca", -0.003, -0.013),
    ("Sushma ki beti", "Sushma", 40, 2400, False, "kachha", 0.015, 0.009),
    ("Rubina ka beta", "Rubina", 11, 2150, False, "kachha", -0.011, 0.001),
    ("Poonam ki beti", "Poonam", 1, 2950, False, "pucca", 0.005, 0.008),
    ("Manju ka beta", "Manju", 35, 2750, False, "kachha", -0.009, -0.011),
    ("Sapna ki beti", "Sapna", 19, 2250, False, "kachha", 0.008, -0.007),
]


def build_babies(seed_date: str) -> list:
    babies = []
    for i, (name, mother, age, weight, preterm, house, dlat, dlon) in enumerate(_ROWS, start=1):
        babies.append({
            "id": f"B{i:02d}",
            "name": name,
            "mother_name": mother,
            "village": VILLAGE["id"],
            "asha_id": "A1",
            "age_days_at_seed": age,
            "seed_date": seed_date,
            "birth_weight_g": weight,
            "preterm": preterm,
            "house_type": house,
            "lat": round(VILLAGE["lat"] + dlat, 5),
            "lon": round(VILLAGE["lon"] + dlon, 5),
            "fictional": True,
        })
    return babies
