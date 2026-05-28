import csv
import os
import sys

base = os.path.dirname(os.path.dirname(__file__))
proj_root = os.path.join(base, 'Django_CarDealer_App-master')
sys.path.insert(0, proj_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cardealer.settings')

import django
django.setup()

from car.models import Car

OUT = os.path.join(base, 'car_list.csv')

with open(OUT, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['id','car_title','car_manufacturer','car_model','car_version','car_color','car_photo'])
    for c in Car.objects.all():
        writer.writerow([c.id, c.car_title, c.car_manufacturer, c.car_model, c.car_version or '', c.car_color or '', c.car_photo.name if c.car_photo else ''])

print('Exported', Car.objects.count(), 'cars to', OUT)
