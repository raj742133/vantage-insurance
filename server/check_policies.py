import sqlite3

conn = sqlite3.connect('vantage.db')
cur = conn.cursor()

print('=== All Policies ===')
cur.execute('SELECT policy_number, title, category, status FROM policies')
for row in cur.fetchall():
    print(f'{row[0]} | {row[1][:40]} | {row[2]} | {row[3]}')

print('\n=== All Claims with Policy Info ===')
cur.execute('''
    SELECT c.id, c.policy_number, p.title, c.type, c.status 
    FROM claims c 
    JOIN policies p ON c.policy_number = p.policy_number
''')
for row in cur.fetchall():
    print(f'{row[0]} | {row[1]} | {row[2][:30]} | {row[3]} | {row[4]}')

print('\n=== Health Shield H-500 Check ===')
cur.execute('''
    SELECT u.email, p.policy_number, p.title, p.status, c.id, c.status 
    FROM users u 
    JOIN policies p ON u.id = p.user_id 
    LEFT JOIN claims c ON c.policy_number = p.policy_number 
    WHERE p.title LIKE '%Shield H-500%' OR p.category = 'HEALTH'
''')
print('User | Policy | Title | Pol Status | Claim | Claim Status')
for row in cur.fetchall():
    print(f'{row[0]} | {row[1]} | {row[2][:20]} | {row[3]} | {row[4] or "None"} | {row[5] or "None"}')

conn.close()
