import os
import sys

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    inner_manage = os.path.join(here, "Django_CarDealer_App-master", "manage.py")
    if not os.path.exists(inner_manage):
        # fallback: look for any nested manage.py
        for root, dirs, files in os.walk(here):
            if 'manage.py' in files:
                inner_manage = os.path.join(root, 'manage.py')
                break
    if not os.path.exists(inner_manage):
        print("Error: couldn't find inner manage.py")
        sys.exit(1)
    os.execv(sys.executable, [sys.executable, inner_manage] + sys.argv[1:])

if __name__ == '__main__':
    main()
