import os
import sys

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from car.models import Car
from django.conf import settings

def main(car_id):
    try:
        c = Car.objects.get(id=int(car_id))
    except Exception as e:
        print('Car not found:', car_id, e)
        return
    print('Car:', c.car_title)
    photo = c.car_photo.name if c.car_photo else ''
    print('Stored photo field:', photo)
    file_path = os.path.join(proj_root, 'media', photo) if photo else ''
    print('File exists:', os.path.exists(file_path) if file_path else False)
    print('Public URL:', f"http://127.0.0.1:8000/media/{photo}" if photo else 'N/A')
    print('Admin URL:', f"http://127.0.0.1:8000/admin/car/car/{c.id}/change/")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: check_car.py <car_id>')
        sys.exit(1)
    main(sys.argv[1])
