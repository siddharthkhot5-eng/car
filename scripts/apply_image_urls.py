import os
import sys
import requests
import shutil
import re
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

def find_image_in_html(html, base_url=None):
    # Look for og:image
    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if m:
        return m.group(1)
    m = re.search(r'<link[^>]+rel=["\']image_src["\'][^>]+href=["\']([^"\']+)["\']', html, re.I)
    if m:
        return m.group(1)
    # fallback: first large <img>
    imgs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', html, re.I)
    if imgs:
        return imgs[0]
    return None

def download_image_from_url(url):
    # If URL points to an HTML page, try to extract an image
    try:
        head = requests.head(url, headers=HEADERS, allow_redirects=True, timeout=15)
        ctype = head.headers.get('content-type', '')
    except Exception:
        head = None
        ctype = ''

    if 'text/html' in ctype or url.endswith('/') or not ctype:
        # fetch page
        r = requests.get(url, headers=HEADERS, timeout=20)
        r.raise_for_status()
        img = find_image_in_html(r.text, base_url=url)
        if not img:
            raise RuntimeError('No image found on page')
        # resolve relative URLs
        if img.startswith('//'):
            img = 'https:' + img
        if img.startswith('/'):
            parts = urlsplit(url)
            img = parts.scheme + '://' + parts.netloc + img
        url_to_download = img
    else:
        url_to_download = url

    r2 = requests.get(url_to_download, headers=HEADERS, stream=True, timeout=30)
    r2.raise_for_status()
    url_path = urlsplit(url_to_download).path
    name = os.path.basename(unquote(url_path))
    if not name:
        name = 'img_' + datetime.now().strftime('%Y%m%d%H%M%S') + '.jpg'
    dest_dir = os.path.join(proj_root, 'media', 'car', 'car_images')
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, name)
    # avoid overwriting: if exists, prefix timestamp
    if os.path.exists(dest_path):
        name = datetime.now().strftime('%Y%m%d%H%M%S_') + name
        dest_path = os.path.join(dest_dir, name)

    with open(dest_path, 'wb') as f:
        shutil.copyfileobj(r2.raw, f)
    return name, dest_path, url_to_download

def apply_for_car(car_id, url):
    try:
        c = Car.objects.get(id=int(car_id))
    except Exception as e:
        print('Car not found:', car_id, e)
        return

    current_photo = c.car_photo.name if c.car_photo else None
    current_path = os.path.join(proj_root, 'media', current_photo) if current_photo else None

    try:
        name, path, final_url = download_image_from_url(url)
    except Exception as e:
        print('Download failed for', car_id, url, e)
        return

    # backup old
    if current_path and os.path.exists(current_path):
        ts = datetime.now().strftime('%Y%m%d%H%M%S')
        backup_dir = os.path.join(proj_root, 'media', 'backup', ts)
        os.makedirs(backup_dir, exist_ok=True)
        try:
            shutil.copy2(current_path, backup_dir)
            print('Backed up current photo to', backup_dir)
        except Exception as e:
            print('Backup failed:', e)

    c.car_photo.name = os.path.join('car', 'car_images', name).replace('\\', '/')
    c.save()
    print('Updated Car', c.id, c.car_title)
    print('Saved file:', path)
    print('Source URL used:', final_url)
    print('Public URL:', f"http://127.0.0.1:8000/media/{c.car_photo.name}")

if __name__ == '__main__':
    if len(sys.argv) < 3 or len(sys.argv) % 2 == 0:
        print('Usage: apply_image_urls.py <car_id> <url> [<car_id> <url> ...]')
        sys.exit(1)
    args = sys.argv[1:]
    pairs = [(args[i], args[i+1]) for i in range(0, len(args), 2)]
    for cid, url in pairs:
        apply_for_car(cid, url)
