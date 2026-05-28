import os
import sys
import requests
import shutil
from urllib.parse import unquote, urlsplit
from datetime import datetime

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from car.models import Car

HEADERS = {'User-Agent': 'DjangoCarDealerBot/1.0 (contact: user@example.com)'}
API = 'https://commons.wikimedia.org/w/api.php'

def search_commons(query, limit=20):
    params = {
        'action': 'query',
        'format': 'json',
        'list': 'search',
        'srsearch': query,
        'srlimit': limit,
        'srnamespace': 6, # File namespace
    }
    r = requests.get(API, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    data = r.json()
    return [s['title'] for s in data.get('query', {}).get('search', [])]

def get_image_url(file_title):
    params = {
        'action': 'query',
        'format': 'json',
        'prop': 'imageinfo',
        'iiprop': 'url|mime',
        'titles': file_title,
    }
    r = requests.get(API, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    data = r.json()
    pages = data.get('query', {}).get('pages', {})
    for p in pages.values():
        for ii in p.get('imageinfo', []) if p.get('imageinfo') else []:
            mime = ii.get('mime', '')
            if mime.startswith('image/'):
                return ii.get('url')
    return None

def download_and_save(url, dest_dir):
    r = requests.get(url, headers=HEADERS, stream=True, timeout=60)
    r.raise_for_status()
    url_path = urlsplit(url).path
    fname = os.path.basename(unquote(url_path))
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, fname)
    with open(dest_path, 'wb') as f:
        shutil.copyfileobj(r.raw, f)
    return fname, dest_path

def ensure_image_for_title(substring, extra_terms=None):
    qs = Car.objects.filter(car_title__icontains=substring)
    if not qs.exists():
        print('No cars found for', substring)
        return
    for c in qs:
        print('\nFound:', c.id, c.car_title)
        photo = c.car_photo.name if c.car_photo else ''
        print('Stored photo:', photo)
        file_exists = os.path.exists(os.path.join(proj_root, 'media', photo)) if photo else False
        print('File exists:', file_exists)
        # If file exists and is an image, skip. Otherwise attempt replacement.
        img_exts = ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif')
        ext = os.path.splitext(photo)[1].lower() if photo else ''
        if file_exists and ext in img_exts:
            print('Skipping — valid image already present')
            continue
        if file_exists and ext not in img_exts:
            print('Existing file is not an image (', ext, ') — will attempt to replace')

        # Build search query
        terms = [c.car_title]
        if extra_terms:
            terms += extra_terms
        query = ' '.join(terms)
        print('Searching Commons for:', query)
        try:
            titles = search_commons(query, limit=30)
        except Exception as e:
            print('Search failed:', e)
            continue

        found_url = None
        for t in titles:
            try:
                img_url = get_image_url(t)
            except Exception:
                img_url = None
            if img_url:
                found_url = img_url
                print('Selected file:', t, img_url)
                break

        if not found_url:
            print('No image found on Commons for', c.car_title)
            continue

        try:
            dest_dir = os.path.join(proj_root, 'media', 'car', 'car_images')
            fname, dest_path = download_and_save(found_url, dest_dir)
            # Backup current photo if exists
            if photo and os.path.exists(os.path.join(proj_root, 'media', photo)):
                ts = datetime.now().strftime('%Y%m%d%H%M%S')
                backup_dir = os.path.join(proj_root, 'media', 'backup', ts)
                os.makedirs(backup_dir, exist_ok=True)
                shutil.copy2(os.path.join(proj_root, 'media', photo), backup_dir)
                print('Backed up old photo to', backup_dir)

            # Update DB
            c.car_photo.name = os.path.join('car', 'car_images', fname).replace('\\', '/')
            c.save()
            print('Updated car', c.id, '->', c.car_title)
            print('New public URL:', f"http://127.0.0.1:8000/media/{c.car_photo.name}")
        except Exception as e:
            print('Failed to download/update for', c.id, e)

if __name__ == '__main__':
    # Titles to fix
    pairs = [
        ('Chevrolet Beat', ['Blue', '2015']),
        ('Ford Aspire', ['Blue', '2019']),
    ]
    for title, extras in pairs:
        ensure_image_for_title(title, extra_terms=extras)
