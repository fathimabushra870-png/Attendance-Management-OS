import sqlite3
conn=sqlite3.connect('instance/attendance.db')
for r in conn.execute("PRAGMA table_info(attendance)"):
    print(r)
conn.close()
