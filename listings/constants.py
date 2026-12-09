"""Аудандар мен жылжымайтын мүлік түрлерінің тұрақтылары."""

DISTRICT_LABELS = {
    "ESIL": "Есіл ауданы",
    "ALMATY": "Алматы ауданы",
    "NURA": "Нұра ауданы",
    "SARYARKA": "Сарыарқа ауданы",
    "BAIKONYR": "Байқоңыр ауданы",
}

KIND_LABELS = {
    "APARTMENT": "Пәтер",
    "HOUSE": "Жеке үй",
    "LAND": "Жер телімі",
    "OFFICE": "Кеңсе",
    "COMMERCIAL": "Коммерциялық нысан",
}

DISTRICTS = list(DISTRICT_LABELS)
KINDS = list(KIND_LABELS)

DISTRICT_CHOICES = list(DISTRICT_LABELS.items())
KIND_CHOICES = list(KIND_LABELS.items())