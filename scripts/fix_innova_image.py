import os
import sys
import requests
import shutil
import time

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from car.models import Car

API_URL = 'https://commons.wikimedia.org/w/api.php'
HEADERS = {'User-Agent': 'CarDealerImageUpdater/1.0 (https://example.com)'}

def find_image(term):
    params = {
        'action': 'query', 'format': 'json', 'generator': 'search',
        'gsrsearch': term, 'gsrnamespace': 6, 'gsrlimit': 10,
        'prop': 'imageinfo', 'iiprop': 'url|mime', 'formatversion': 2,
    }
    r = requests.get(API_URL, params=params, timeout=15, headers=HEADERS)
    r.raise_for_status()
    data = r.json()
    pages = data.get('query', {}).get('pages', [])
    for p in pages:
        info = p.get('imageinfo', [])
        if not info:
            continue
        mime = info[0].get('mime','')
        if mime and mime.startswith('image'):
            return info[0].get('url'), mime
    return None, None

def download(url, dest):
    r = requests.get(url, stream=True, timeout=30, headers=HEADERS)
    r.raise_for_status()
    with open(dest, 'wb') as f:
        for chunk in r.iter_content(8192):
            if chunk:
                f.write(chunk)

def main():
    terms = [
        'Toyota Innova Crysta 2018',
        'Innova Crysta 2018 exterior',
        'Toyota Innova Crysta 2018 front view',
        'Toyota Innova Crysta 2018 2.4',
        'Toyota Innova Crysta 2018 image',
    ]
    media_dir = os.path.join(proj_root, 'media', 'car', 'car_images')
    os.makedirs(media_dir, exist_ok=True)
    found = None
    for t in terms:
        try:
            url, mime = find_image(t)
        except Exception as e:
            url = None
        if url:
            found = (url, mime, t)
            break
    if not found:
        print('No image found on Commons for Innova Crysta')
        return
    url, mime, used_term = found
    ext = '.jpg'
    if '/' in mime:
        ext = '.' + mime.split('/')[-1]
    fname = 'toyota-innova-crysta-2018' + ext
    dest = os.path.join(media_dir, fname)

    # backup existing PDF if present
    existing_pdf = os.path.join(media_dir, 'toyota-innova-crysta-2018.pdf')
    backup_root = os.path.join(proj_root, 'media', 'backup', time.strftime('%Y%m%d%H%M%S'))
    os.makedirs(backup_root, exist_ok=True)
    if os.path.exists(existing_pdf):
        shutil.move(existing_pdf, os.path.join(backup_root, os.path.basename(existing_pdf)))

    print('Downloading', url)
    download(url, dest)

    # update DB: find car with title containing 'Innova Crysta' or id 29
    try:
        car = Car.objects.filter(car_title__icontains='Innova Crysta').first()
        if not car:
            car = Car.objects.get(id=29)
    except Exception as e:
        print('Car lookup failed', e)
        return
    rel = os.path.join('car', 'car_images', fname).replace('\\','/')
    car.car_photo.name = rel
    car.save()

    print('Replaced Innova image using term:', used_term)
    print('Public URL: http://127.0.0.1:8000/media/' + rel)

if __name__ == '__main__':
    main()
