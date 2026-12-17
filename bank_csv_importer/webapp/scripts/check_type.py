import sqlite3
conn = sqlite3.connect('..\\transactions.db')
c = conn.cursor()
val = 'bills & payments'
c.execute('SELECT COUNT(*) FROM transactions WHERE LOWER(type)=?', (val,))
print(c.fetchone()[0])
conn.close()
