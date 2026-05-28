import sqlite3
import os

DB = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'db.sqlite3')

def main():
    if not os.path.exists(DB):
        print('ERROR: db.sqlite3 not found at', DB)
        return
    con = sqlite3.connect(DB)
    cur = con.cursor()
    try:
        cur.execute("SELECT username, is_superuser FROM auth_user")
        rows = cur.fetchall()
        if not rows:
            print('No users found')
            return
        for r in rows:
            print(r[0] + (" [SUPER]" if r[1] else ""))
    except Exception as e:
        print('ERROR:', e)
    finally:
        con.close()

if __name__ == '__main__':
    main()
