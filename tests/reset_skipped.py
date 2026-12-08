"""Сбрасывает skipped обратно в pending (одноразовый скрипт)."""
import sqlite3
conn = sqlite3.connect("yt_uploader.db")
conn.execute("UPDATE videos SET status = 'pending', attempts = 0, error = NULL WHERE status = 'skipped'")
conn.commit()
conn.close()
print("Сброшено в очередь")