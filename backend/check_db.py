import sqlite3

try:
    conn = sqlite3.connect('exam_seating.db')
    cur = conn.cursor()
    cur.execute('SELECT name FROM sqlite_master WHERE type="table"')
    tables = cur.fetchall()
    print('Tables found:', tables)

    for table_name in ['Students', 'Halls', 'Exam', 'Allocation']:
        cur.execute(f'SELECT COUNT(*) FROM {table_name}')
        count = cur.fetchone()[0]
        print(f'{table_name}: {count} records')

    conn.close()
    print('Database check completed successfully')
except Exception as e:
    print(f'Error: {e}')