"""
Central configuration for the price tracker.

All runtime settings are read from environment variables (via a .env file),
with sensible defaults for local development. PRODUCTS and DEFAULT_ALERT_LIMITS
are edited directly in this file.
"""

import os

from dotenv import load_dotenv


load_dotenv()


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

DB_NAME: str = os.getenv('DB_NAME', 'precos.db')


# ---------------------------------------------------------------------------
# Scheduler
# ---------------------------------------------------------------------------

SCRAPE_INTERVAL_MINUTES: int = int(os.getenv('SCRAPE_INTERVAL_MINUTES', '60'))


# ---------------------------------------------------------------------------
# WhatsApp
# ---------------------------------------------------------------------------

WHATSAPP_PHONE:    str  = os.getenv('WHATSAPP_PHONE', '5511999999999')
WHATSAPP_ENABLED:  bool = os.getenv('WHATSAPP_ENABLED', 'false').lower() == 'true'


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

REQUEST_TIMEOUT: int = 15
REQUEST_RETRY:   int = 3

USER_AGENT: str = os.getenv(
    'USER_AGENT',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
    'AppleWebKit/537.36 (KHTML, like Gecko) '
    'Chrome/124.0.0.0 Safari/537.36',
)

DEFAULT_HEADERS: dict[str, str] = {
    'User-Agent':      USER_AGENT,
    'Accept-Language': 'pt-BR,pt;q=0.9',
}


# ---------------------------------------------------------------------------
# Monitored products
# ---------------------------------------------------------------------------
# Each entry must have: nome, url, site, categoria.
# Optional: seletor_preco, seletor_nome (override the defaults in scraper.py).

PRODUCTS: list[dict] = [
    {
        'nome':           'Apple iPhone 17 Pro Max (256 GB) - Laranja cósmico',
        'url':            'https://www.amazon.com.br/Apple-iPhone-17-Pro-Max/dp/B0FQHGM3B1/?_encoding=UTF8&pd_rd_w=RFTzk&content-id=amzn1.sym.9d4cd3f8-955c-4000-9b8a-43f9dce62737%3Aamzn1.symc.050ea944-f1cf-4610-b462-3b604f2f4082&pf_rd_p=9d4cd3f8-955c-4000-9b8a-43f9dce62737&pf_rd_r=7E58YJTQ45DFVFC800V3&pd_rd_wg=8gEEz&pd_rd_r=4be8c3e9-3dea-44bb-a2f4-03ca119ace38&ref_=pd_hp_d_btf_ci_mcx_mr_ca_id_hp_d&th=1',
        'site':           'Amazon',
        'categoria':      'Armazenamento',
        'seletor_preco':  'span.a-price-whole',
        'seletor_nome':   '#productTitle',
    },
    # Add more products here...
]


# ---------------------------------------------------------------------------
# Default price alert thresholds  (product name -> target price in R$)
# ---------------------------------------------------------------------------

DEFAULT_ALERT_LIMITS: dict[str, float] = {
    'Apple iPhone 17 Pro Max (256 GB) - Laranja cósmico': 9881.00,
}