"""Keeps the best score and the unlocked levels from one game to the next."""
import json
import os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'save.json')


def load():
    save = {'best_score': 0, 'unlocked': 1}
    try:
        with open(PATH, encoding='utf-8') as file:
            content = json.load(file)
        save.update({key: int(content[key]) for key in save if key in content})
    except (OSError, ValueError, TypeError):
        # No save yet, or a damaged one: start from scratch
        pass
    return save


def store(save):
    try:
        with open(PATH, 'w', encoding='utf-8') as file:
            json.dump(save, file)
    except OSError as error:
        print('The best score could not be saved:', error)
