import os, aiosqlite
DB = os.getenv("DATABASE_PATH", "data/bot.db")
async def init_db():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    async with aiosqlite.connect(DB) as db:
        await db.executescript("""
        CREATE TABLE IF NOT EXISTS admins(user_id INTEGER PRIMARY KEY, added_by INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS resources(id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, kind TEXT NOT NULL, resource_id TEXT NOT NULL, name TEXT NOT NULL);
        """)
        await db.commit()
async def add_admin(uid, by):
    async with aiosqlite.connect(DB) as db:
        await db.execute("INSERT OR REPLACE INTO admins VALUES(?,?)", (uid, by)); await db.commit()
async def remove_admin(uid):
    async with aiosqlite.connect(DB) as db:
        await db.execute("DELETE FROM admins WHERE user_id=?", (uid,)); await db.commit()
async def list_admins():
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT user_id FROM admins")
        return [r[0] for r in await cur.fetchall()]
async def set_setting(k,v):
    async with aiosqlite.connect(DB) as db:
        await db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (k,v)); await db.commit()
async def list_resources(owner):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT id,kind,name,resource_id FROM resources WHERE owner_id=?", (owner,))
        return await cur.fetchall()
async def record_resource(owner,kind,rid,name):
    async with aiosqlite.connect(DB) as db:
        await db.execute("INSERT INTO resources(owner_id,kind,resource_id,name) VALUES(?,?,?,?)", (owner,kind,rid,name)); await db.commit()

async def get_setting(k):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT value FROM settings WHERE key=?", (k,))
        row = await cur.fetchone()
        return row[0] if row else None
