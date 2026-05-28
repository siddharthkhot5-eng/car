import os
import sys
import shutil
from datetime import datetime

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from car.models import Car

def main(car_id, new_filename):
    try:
        c = Car.objects.get(id=int(car_id))
    except Exception as e:
        print('Car not found:', car_id, e)
        return

    media_subpath = os.path.join('car', 'car_images')
    new_field_value = os.path.join(media_subpath, new_filename).replace('\\', '/')

    # Paths on disk
    current_photo = c.car_photo.name if c.car_photo else None
    current_path = os.path.join(proj_root, 'media', current_photo) if current_photo else None
    new_path = os.path.join(proj_root, 'media', media_subpath, new_filename)

    if not os.path.exists(new_path):
        print('New image not found on disk:', new_path)
        return

    # Backup current file if exists
    if current_path and os.path.exists(current_path):
        ts = datetime.now().strftime('%Y%m%d%H%M%S')
        backup_dir = os.path.join(proj_root, 'media', 'backup', ts)
        os.makedirs(backup_dir, exist_ok=True)
        try:
            shutil.copy2(current_path, backup_dir)
            print('Backed up current photo to', backup_dir)
        except Exception as e:
            print('Failed to backup current photo:', e)

    # Update DB field
    c.car_photo.name = new_field_value
    c.save()
    print('Updated Car', c.id, '->', c.car_title)
    print('New stored photo field:', c.car_photo.name)
    print('Public URL:', f"http://127.0.0.1:8000/media/{c.car_photo.name}")
    print('Admin URL:', f"http://127.0.0.1:8000/admin/car/car/{c.id}/change/")


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('Usage: set_car_image.py <car_id> <new_filename>')
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
