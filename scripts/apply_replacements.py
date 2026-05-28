import csv
import os
import sys
import shutil
import time
import requests

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from django.conf import settings
from car.models import Car

API_URL = 'https://commons.wikimedia.org/w/api.php'
HEADERS = {'User-Agent': 'CarDealerImageUpdater/1.0 (https://example.com)'}

def extract_search_term(url):
    # naive extraction: look for 'search=' param
    import urllib.parse as up
    parts = up.urlparse(url)
    q = up.parse_qs(parts.query)
    if 'search' in q:
        return q['search'][0]
    return None

def find_commons_image(search_term):
    params = {
        'action': 'query',
        'format': 'json',
        'generator': 'search',
        'gsrsearch': search_term,
        'gsrnamespace': 6,  # File namespace
        'gsrlimit': 1,
        'prop': 'imageinfo',
        'iiprop': 'url|mime',
        'formatversion': 2,
    }
    r = requests.get(API_URL, params=params, timeout=15, headers=HEADERS)
    r.raise_for_status()
    data = r.json()
    pages = data.get('query', {}).get('pages', [])
    if not pages:
        return None
    page = pages[0]
    info = page.get('imageinfo', [])
    if not info:
        return None
    return info[0].get('url')

def download_image(url, dest_path):
    r = requests.get(url, stream=True, timeout=30, headers=HEADERS)
    r.raise_for_status()
    with open(dest_path, 'wb') as f:
        for chunk in r.iter_content(8192):
            if chunk:
                f.write(chunk)

def main(csv_path):
    if not os.path.exists(csv_path):
        print('CSV not found:', csv_path)
        return
    out_urls = []
    timestamp = time.strftime('%Y%m%d%H%M%S')
    backup_root = os.path.join(proj_root, 'media', 'backup', timestamp)
    os.makedirs(backup_root, exist_ok=True)

    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                car_id = row['id'].strip()
            except Exception:
                continue
            search_url = row.get('suggested_search_url','').strip()
            target_path = row.get('target_path','').strip()
            if not target_path:
                print('No target for', car_id); continue
            # convert target_path like media/car/car_images/name.jpg -> relative after media/
            rel = target_path
            if rel.startswith('media/'):
                rel = rel[len('media/'):]
            dest_full = os.path.join(proj_root, 'media', rel)
            dest_dir = os.path.dirname(dest_full)
            os.makedirs(dest_dir, exist_ok=True)

            # determine search term
            term = extract_search_term(search_url) if search_url else ''
            if not term:
                # fallback to manufacturer+model+year from csv
                term_parts = [row.get('manufacturer',''), row.get('model',''), row.get('year','')]
                term = ' '.join([p for p in term_parts if p])

            print('Processing', car_id, term)
            img_url = None
            try:
                img_url = find_commons_image(term)
            except Exception as e:
                print('API error for', term, e)
            if not img_url:
                print('No image found for', car_id, term)
                continue

            # backup existing
            if os.path.exists(dest_full):
                shutil.move(dest_full, os.path.join(backup_root, os.path.basename(dest_full)))

            # download
            try:
                download_image(img_url, dest_full)
            except Exception as e:
                print('Download failed for', img_url, e)
                continue

            # update DB car_photo
            try:
                c = Car.objects.get(id=int(car_id))
                c.car_photo.name = rel.replace('\\','/')
                c.save()
            except Exception as e:
                print('DB update failed for', car_id, e)

            rel_url = rel.replace('\\', '/')
            public_url = "http://127.0.0.1:8000/media/" + rel_url
            out_urls.append((car_id, public_url))
            print('Updated', car_id, public_url)

    print('\nSummary:')
    for cid, url in out_urls:
        print(cid, url)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: apply_replacements.py <replacement_suggestions.csv>')
        sys.exit(1)
    main(sys.argv[1])
