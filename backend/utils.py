import json
import os
import random

MONTHS = [
    "января", "февраля", "марта",
    "апреля", "мая", "июня",
    "июля", "августа", "сентября",
    "октября", "ноября", "декабря",
]

ASSETS_PATH = os.path.join(os.path.dirname(__file__), '..', 'assets')
DATA_PATH = os.path.join(ASSETS_PATH, 'data')
DATE_IMAGES_PATH = os.path.join(ASSETS_PATH, 'images', 'date')


def _load_json(name: str) -> dict:
    with open(os.path.join(DATA_PATH, name), encoding='utf-8') as f:
        return json.load(f)


dates = _load_json('dates.json')
tests = _load_json('tests.json')

_date_images = [
    os.path.splitext(f)[0]
    for f in os.listdir(DATE_IMAGES_PATH)
    if os.path.isfile(os.path.join(DATE_IMAGES_PATH, f))
]


def get_month(number: int) -> str:
    return MONTHS[number - 1]


def get_date(date: str, default: str) -> tuple[str, str]:
    if date in dates:
        return dates[date]['image'], dates[date]['text']
    return random.choice(_date_images), default


def calculate_test(chapter: str, data: dict) -> float:
    questions = tests[chapter]
    if not questions:
        return 0.0

    result = 0.0
    for key, value in data.items():
        kind = key[0]

        if kind == 'f':
            q = key[1:]
            if questions[q].lower() == value.lower():
                result += 1

        elif kind == 'b':
            q_num, choice = map(int, key[1:].split('v'))
            correct = questions[str(q_num)]
            if choice in correct:
                result += 1 / len(correct)

        elif kind == 'r':
            q = key[1:]
            choice = int(value[1:])
            if choice in questions[q]:
                result += 1

    return round(result / len(questions) * 100, 2)
