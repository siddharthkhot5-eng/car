import os
import sys
import time
import shutil
import requests

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from django.contrib.auth import get_user_model
from car.models import Car

API_URL = 'https://commons.wikimedia.org/w/api.php'
HEADERS = {'User-Agent': 'CarDealerImageUpdater/1.0 (https://example.com)'}

def find_commons_image(search_term):
    params = {
        'action': 'query',
        'format': 'json',
        'generator': 'search',
        'gsrsearch': search_term,
        'gsrnamespace': 6,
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
    return pages[0].get('imageinfo', [])[0].get('url')

def download_image(url, dest):
    r = requests.get(url, stream=True, timeout=30, headers=HEADERS)
    r.raise_for_status()
    with open(dest, 'wb') as f:
        for chunk in r.iter_content(8192):
            if chunk:
                f.write(chunk)

def slugify(name):
    return ''.join(c if c.isalnum() or c=='-' else '-' for c in name.strip().lower()).replace('--','-')

cars = [
    ('Toyota Corolla Altis 2019','Toyota','Corolla Altis',2019,'White',2500000),
    ('Honda Jazz 2018','Honda','Jazz',2018,'Silver',800000),
    ('Ford Figo 2018','Ford','Figo',2018,'Red',550000),
    ('Nissan Sunny 2019','Nissan','Sunny',2019,'White',700000),
    ('Chevrolet Beat 2015','Chevrolet','Beat',2015,'Blue',300000),
    ('Toyota Innova Crysta 2018','Toyota','Innova Crysta',2018,'Grey',1800000),
    ('Honda Amaze 2019','Honda','Amaze',2019,'Black',650000),
    ('Maruti Baleno 2020','Maruti Suzuki','Baleno',2020,'Silver',750000),
    ('Hyundai Venue 2019','Hyundai','Venue',2019,'Red',900000),
    ('Kia Seltos 2020','Kia','Seltos',2020,'White',1200000),
    ('Renault Duster 2018','Renault','Duster',2018,'Brown',700000),
    ('Ford Aspire 2019','Ford','Aspire',2019,'Blue',600000),
    ('Volkswagen Vento 2018','Volkswagen','Vento',2018,'Black',650000),
    ('Skoda Octavia 2017','Skoda','Octavia',2017,'Silver',900000),
    ('BMW 3 Series 2016','BMW','3 Series',2016,'White',2200000),
]

User = get_user_model()
try:
    admin = User.objects.get(username='admin')
except Exception:
    admin = User.objects.first()

media_root = os.path.join(proj_root, 'media', 'car', 'car_images')
os.makedirs(media_root, exist_ok=True)
backup_root = os.path.join(proj_root, 'media', 'backup', time.strftime('%Y%m%d%H%M%S'))
os.makedirs(backup_root, exist_ok=True)

created = []
for title, maker, model, year, color, price in cars:
    search = f"{maker} {model} {year}"
    print('Searching Commons for', search)
    try:
        img_url = find_commons_image(search)
    except Exception as e:
        print('API error', e); img_url = None
    if not img_url:
        print('No image found for', title, '- skipping')
        continue
    ext = os.path.splitext(img_url)[1].split('?')[0]
    fname = f"{slugify(title)}{ext}"
    dest = os.path.join(media_root, fname)
    try:
        download_image(img_url, dest)
    except Exception as e:
        print('Download failed', e); continue
    rel_path = os.path.join('car', 'car_images', fname).replace('\\','/')
    # create Car
    try:
        c = Car(
            car_title=title,
            make_year=year,
            car_manufacturer=maker,
            car_model=model,
            car_color=color,
            expected_selling_price=price,
            user=admin,
        )
        c.car_photo.name = rel_path
        c.save()
        created.append((c.id, f"http://127.0.0.1:8000/media/{rel_path}"))
        print('Created', c.id)
    except Exception as e:
        print('DB create failed', e)

print('\nCreated cars:')
for cid, url in created:
    print(cid, url)
