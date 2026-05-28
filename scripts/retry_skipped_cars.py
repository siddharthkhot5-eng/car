import os
import sys
import requests
import time

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from car.models import Car
from django.contrib.auth import get_user_model

API_URL = 'https://commons.wikimedia.org/w/api.php'
HEADERS = {'User-Agent': 'CarDealerImageUpdater/1.0 (https://example.com)'}

def find_commons_image(term):
    params = {
        'action': 'query', 'format': 'json', 'generator': 'search',
        'gsrsearch': term, 'gsrnamespace': 6, 'gsrlimit': 1,
        'prop': 'imageinfo', 'iiprop': 'url|mime', 'formatversion': 2,
    }
    r = requests.get(API_URL, params=params, timeout=15, headers=HEADERS)
    r.raise_for_status()
    data = r.json()
    pages = data.get('query', {}).get('pages', [])
    if not pages:
        return None
    info = pages[0].get('imageinfo', [])
    if not info:
        return None
    return info[0].get('url')

def download_image(url, dest):
    r = requests.get(url, stream=True, timeout=30, headers=HEADERS)
    r.raise_for_status()
    with open(dest, 'wb') as f:
        for chunk in r.iter_content(8192):
            if chunk:
                f.write(chunk)

def slugify(name):
    return ''.join(c if c.isalnum() or c=='-' else '-' for c in name.strip().lower()).replace('--','-')

targets = [
    {
        'title': 'Toyota Innova Crysta 2018',
        'manufacturer': 'Toyota', 'model': 'Innova Crysta', 'year': '2018', 'color': 'Grey',
        'search_terms': ['Toyota Innova Crysta 2018', 'Innova Crysta 2018', 'Innova Crysta 2018 Toyota', 'Toyota Innova Crysta 2.4 2018']
    },
    {
        'title': 'Maruti Baleno 2020',
        'manufacturer': 'Maruti Suzuki', 'model': 'Baleno', 'year': '2020', 'color': 'Silver',
        'search_terms': ['Maruti Baleno 2020', 'Baleno 2020', 'Maruti Suzuki Baleno 2020']
    }
]

media_root = os.path.join(proj_root, 'media', 'car', 'car_images')
os.makedirs(media_root, exist_ok=True)

User = get_user_model()
try:
    admin = User.objects.get(username='admin')
except Exception:
    admin = User.objects.first()

created = []
for t in targets:
    found_url = None
    for term in t['search_terms']:
        try:
            found_url = find_commons_image(term)
        except Exception:
            found_url = None
        if found_url:
            print('Found image for', t['title'], 'using', term)
            break
    if not found_url:
        print('No image found for', t['title'])
        continue
    ext = os.path.splitext(found_url)[1].split('?')[0]
    if not ext:
        ext = '.jpg'
    fname = slugify(t['title']) + ext
    dest = os.path.join(media_root, fname)
    try:
        download_image(found_url, dest)
    except Exception as e:
        print('Download failed for', t['title'], e)
        continue
    rel = os.path.join('car', 'car_images', fname).replace('\\','/')
    # create or update car
    car_obj = None
    try:
        car_obj = Car.objects.filter(car_title__icontains=t['model']).first()
        if car_obj:
            car_obj.car_photo.name = rel
            car_obj.save()
            created.append((car_obj.id, rel))
            print('Updated existing car', car_obj.id)
        else:
            c = Car(
                car_title=t['title'], make_year=int(t['year']), car_manufacturer=t['manufacturer'],
                car_model=t['model'], car_color=t['color'], expected_selling_price=500000, user=admin
            )
            c.car_photo.name = rel
            c.save()
            created.append((c.id, rel))
            print('Created car', c.id)
    except Exception as e:
        print('DB error for', t['title'], e)

print('\nDone. Results:')
for cid, rel in created:
    print(cid, f"http://127.0.0.1:8000/media/{rel}")
