"""
Database module for price tracking and alerts.

Handles SQLite operations for monitored product prices and price alerts.
"""

import sqlite3
import logging
from contextlib import contextmanager

from config import DB_NAME


# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------

@contextmanager
def get_connection():
    """Context manager that yields a SQLite connection with auto commit/rollback."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

def init_db():
    """Create tables if they don't already exist."""
    with get_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS precos (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                nome         TEXT NOT NULL,
                preco        REAL,
                url          TEXT,
                site         TEXT,
                categoria    TEXT,
                data_coleta  TEXT
            )
        ''')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS alertas (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                nome    TEXT NOT NULL UNIQUE,
                limite  REAL,
                ativo   INTEGER DEFAULT 1
            )
        ''')


# ---------------------------------------------------------------------------
# Precos (prices)
# ---------------------------------------------------------------------------

def insert_preco(dado):
    """Insert a single price record. `dado` must be a dict with the expected keys."""
    sql = (
        'INSERT INTO precos (nome, preco, url, site, categoria, data_coleta) '
        'VALUES (:nome, :preco, :url, :site, :categoria, :data_coleta)'
    )
    with get_connection() as conn:
        return conn.execute(sql, dado).lastrowid


def insert_precos_batch(dados):
    """Insert several price records at once. Returns a list of inserted row IDs."""
    return [insert_preco(d) for d in dados]


def get_historico(nome=None, dias=30):
    """Return price history for the last `dias` days, optionally filtered by name."""
    sql = 'SELECT * FROM precos WHERE data_coleta >= datetime("now", ?)'
    params = [f'-{dias} days']

    if nome:
        sql += ' AND nome LIKE ?'
        params.append(f'%{nome}%')

    sql += ' ORDER BY data_coleta DESC'

    with get_connection() as conn:
        return [dict(r) for r in conn.execute(sql, params)]


def get_ultimo_preco(nome):
    """Return the most recent price record matching `nome`, or None."""
    sql = 'SELECT * FROM precos WHERE nome LIKE ? ORDER BY data_coleta DESC LIMIT 1'
    with get_connection() as conn:
        r = conn.execute(sql, (f'%{nome}%',)).fetchone()
    return dict(r) if r else None


def get_preco_anterior(nome):
    """Return the previous price record (second-most-recent) matching `nome`, or None."""
    sql = (
        'SELECT * FROM precos WHERE nome LIKE ? '
        'ORDER BY data_coleta DESC LIMIT 1 OFFSET 1'
    )
    with get_connection() as conn:
        r = conn.execute(sql, (f'%{nome}%',)).fetchone()
    return dict(r) if r else None


def get_produtos_monitorados():
    """Return one row per distinct product with its latest collection info."""
    sql = '''
        SELECT nome,
               MAX(preco)       AS ultimo_preco,
               site,
               categoria,
               url,
               MAX(data_coleta) AS ultima_coleta
        FROM precos
        GROUP BY nome
    '''
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(sql)]


# ---------------------------------------------------------------------------
# Alertas (alerts)
# ---------------------------------------------------------------------------

def insert_alerta(nome, limite, ativo=True):
    """Insert or update an alert by `nome` (upsert)."""
    sql = '''
        INSERT INTO alertas (nome, limite, ativo)
        VALUES (?, ?, ?)
        ON CONFLICT(nome) DO UPDATE SET
            limite = excluded.limite,
            ativo  = excluded.ativo
    '''
    with get_connection() as conn:
        return conn.execute(sql, (nome, limite, int(ativo))).lastrowid


def get_alertas(ativos_apenas=False):
    """Return all alerts, or only active ones if `ativos_apenas` is True."""
    sql = 'SELECT * FROM alertas'
    if ativos_apenas:
        sql += ' WHERE ativo = 1'
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(sql)]


def delete_alerta(id):
    """Delete an alert by id. Returns True if a row was removed."""
    with get_connection() as conn:
        return conn.execute('DELETE FROM alertas WHERE id = ?', (id,)).rowcount > 0


def toggle_alerta(id):
    """Flip the `ativo` flag of an alert. Returns True if a row was updated."""
    sql = '''
        UPDATE alertas
        SET ativo = CASE WHEN ativo = 1 THEN 0 ELSE 1 END
        WHERE id = ?
    '''
    with get_connection() as conn:
        return conn.execute(sql, (id,)).rowcount > 0