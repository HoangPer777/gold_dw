"""Helper: create standard data and log directories for the project.

Run this when you clone the repo or need to recreate the folder layout used by crawlers/transformer.
"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = [
    os.path.join(BASE_DIR, 'data', 'raw'),
    os.path.join(BASE_DIR, 'data', 'craw'),
    os.path.join(BASE_DIR, 'data', 'transformed'),
    os.path.join(BASE_DIR, 'logs'),
]

if __name__ == '__main__':
    for d in DIRS:
        os.makedirs(d, exist_ok=True)
        print(f'Ensured: {d}')
    print('All data/log directories are ready.')
