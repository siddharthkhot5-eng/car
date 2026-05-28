import os
import sys
import requests
import shutil
from urllib.parse import urlsplit, unquote
from datetime import datetime

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from car.models import Car

HEADERS = {'User-Agent': 'DjangoCarDealerBot/1.0 (contact: user@example.com)'}
DDG_IJS = 'https://duckduckgo.com/i.js'

def ddg_image_search(query, max_results=30):
    params = {'q': query}
    try:
        r = requests.get(DDG_IJS, params=params, headers=HEADERS, timeout=20)
        r.raise_for_status()
        data = r.json()
        return data.get('results', [])
    except Exception as e:
        print('DuckDuckGo search failed:', e)
        return []

def download_image(url, dest_dir):
    r = requests.get(url, headers=HEADERS, stream=True, timeout=30)
    r.raise_for_status()
    path = urlsplit(url).path
    name = os.path.basename(unquote(path))
    if not name:
        name = 'img_' + datetime.now().strftime('%Y%m%d%H%M%S') + '.jpg'
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, name)
    with open(dest_path, 'wb') as f:
        shutil.copyfileobj(r.raw, f)
    return name, dest_path

def replace_if_nonimage(car):
    photo = car.car_photo.name if car.car_photo else ''
    photo_path = os.path.join(proj_root, 'media', photo) if photo else ''
    img_exts = ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif')
    ext = os.path.splitext(photo)[1].lower() if photo else ''

    if photo and os.path.exists(photo_path) and ext in img_exts:
        print('Car', car.id, 'has valid image already:', photo)
        return False

    # Use actual model fields: `car_color` and `make_year`
    query = f"{car.car_title} {getattr(car, 'car_color', '') or ''} {getattr(car, 'make_year', '') or ''} car".strip()
    print('\nSearching for:', query)
    results = ddg_image_search(query, max_results=50)
    chosen = None
    for r in results:
        img_url = r.get('image') or r.get('thumbnail') or r.get('url')
        if not img_url:
            continue
        path = urlsplit(img_url).path
        ext2 = os.path.splitext(path)[1].lower()
        if ext2 in img_exts:
            chosen = img_url
            break

    if not chosen:
        print('No suitable web image found for', car.car_title)
        return False

    try:
        dest_dir = os.path.join(proj_root, 'media', 'car', 'car_images')
        name, dest_path = download_image(chosen, dest_dir)

        # Backup existing file if present
        if photo and os.path.exists(photo_path):
            ts = datetime.now().strftime('%Y%m%d%H%M%S')
            backup_dir = os.path.join(proj_root, 'media', 'backup', ts)
            os.makedirs(backup_dir, exist_ok=True)
            shutil.copy2(photo_path, backup_dir)
            print('Backed up', photo, 'to', backup_dir)

        car.car_photo.name = os.path.join('car', 'car_images', name).replace('\\', '/')
        car.save()
        print('Updated car', car.id, '->', car.car_title)
        print('New URL:', f"http://127.0.0.1:8000/media/{car.car_photo.name}")
        return True
    except Exception as e:
        print('Failed to download/update image:', e)
        return False

def main():
    targets = [
        ('Chevrolet Beat', 2015),
        ('Ford Aspire', 2019),
    ]
    for title, year in targets:
        # model has `make_year` and `car_color` fields
        qs = Car.objects.filter(car_title__icontains=title, make_year__icontains=str(year))
        if not qs.exists():
            qs = Car.objects.filter(car_title__icontains=title)
        for c in qs:
            replace_if_nonimage(c)

if __name__ == '__main__':
    main()
