"""
Database seeder for development and testing.

Generates synthetic price history with realistic random walk fluctuations
for all configured products, then inserts the default price alerts.
"""

import random
from datetime import datetime, timedelta

from database import init_db, insert_precos_batch, insert_alerta
from config import PRODUCTS, DEFAULT_ALERT_LIMITS


# ---------------------------------------------------------------------------
# Base prices for the random walk (fallback: R$ 100.00)
# ---------------------------------------------------------------------------

PRECOS_BASE: dict[str, float] = {
    'SSD Kingston A400 480GB':               249.90,
    'Monitor LG UltraGear 27GN750':         1799.00,
    'RTX 4060 Ti 16GB':                     3499.00,
    'Memória RAM Corsair Vengeance 16GB DDR5': 479.90,
}


# ---------------------------------------------------------------------------
# Seeder
# ---------------------------------------------------------------------------

def seed(dias: int = 30) -> None:
    """
    Populate the database with `dias` days of synthetic price history.

    Each product's price follows a random walk bounded to ±20 % of its base
    price, with a daily drift of up to ±3 %.
    """
    init_db()
    regs = []

    for p in PRODUCTS:
        base  = PRECOS_BASE.get(p['nome'], 100.0)
        preco = base

        for i in range(dias, 0, -1):
            drift = random.uniform(-0.03, 0.03)
            preco = max(base * 0.8, min(base * 1.2, preco * (1 + drift)))
            regs.append({
                'nome':        p['nome'],
                'preco':       round(preco, 2),
                'url':         p['url'],
                'site':        p['site'],
                'categoria':   p.get('categoria', 'Geral'),
                'data_coleta': (datetime.now() - timedelta(days=i)).isoformat(),
            })

    ids = insert_precos_batch(regs)

    for nome, limite in DEFAULT_ALERT_LIMITS.items():
        insert_alerta(nome, limite)

    print(f'{len(ids)} registro(s) e {len(DEFAULT_ALERT_LIMITS)} alerta(s) inseridos.')


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    seed()