import os
import sys

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from car.models import Car

for c in Car.objects.order_by('-id')[:30]:
    photo = c.car_photo.name if c.car_photo else ''
    print(c.id, c.car_title, photo, f"http://127.0.0.1:8000/media/{photo}" if photo else '')
