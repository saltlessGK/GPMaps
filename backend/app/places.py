"""City list for user reports.

Reports point to a city from this list and never store exact coordinates, so a
report cannot reveal where a person was. Points are approximate city centres.
"""

# id: (name shown to users, conflict, latitude, longitude)
PLACES = {
    "kyiv": ("Kyiv", "russia-ukraine", 50.45, 30.52),
    "kharkiv": ("Kharkiv", "russia-ukraine", 49.99, 36.23),
    "odesa": ("Odesa", "russia-ukraine", 46.48, 30.72),
    "dnipro": ("Dnipro", "russia-ukraine", 48.46, 35.05),
    "lviv": ("Lviv", "russia-ukraine", 49.84, 24.03),
    "yangon": ("Yangon", "myanmar", 16.84, 96.17),
    "mandalay": ("Mandalay", "myanmar", 21.96, 96.09),
    "naypyidaw": ("Naypyidaw", "myanmar", 19.76, 96.08),
    "sittwe": ("Sittwe", "myanmar", 20.15, 92.90),
    "myitkyina": ("Myitkyina", "myanmar", 25.38, 97.40),
    "stepanakert": ("Stepanakert (Khankendi)", "nagorno-karabakh-2020", 39.82, 46.75),
    "shushi": ("Shushi (Shusha)", "nagorno-karabakh-2020", 39.76, 46.75),
    "ganja": ("Ganja", "nagorno-karabakh-2020", 40.68, 46.36),
    "barda": ("Barda", "nagorno-karabakh-2020", 40.37, 47.13),
}