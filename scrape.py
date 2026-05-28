"""
Scraper module for product prices.

Fetches and parses product pages from supported sites (Amazon, Kabum, Terabyte)
and returns normalized price records.
"""

import re
import logging
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from config import DEFAULT_HEADERS, REQUEST_TIMEOUT, REQUEST_RETRY


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Site-specific CSS selectors
# ---------------------------------------------------------------------------

SELETORES = {
    'amazon': {
        'preco': [
            'span.a-price-whole',
            'span.a-price span.a-offscreen',
            '#priceblock_ourprice',
            '.a-color-price',
            'meta[itemprop="price"]',
        ],
        'nome': [
            '#productTitle',
            'h1.a-size-large',
            'h1',
            'title',
        ],
    },
    'kabum': {
        'preco': [
            'h3.finalPrice',
            'span.regularPrice',
            'meta[itemprop="price"]',
        ],
        'nome': [
            'h1.productName',
            'h1',
            'title',
        ],
    },
    'terabyte': {
        'preco': [
            'span.price',
            'div.product-price span',
            'meta[itemprop="price"]',
        ],
        'nome': [
            'h1.product-title',
            'h1',
            'title',
        ],
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _limpar_preco(texto):
    """Convert a raw price string (e.g. 'R$ 1.299,90') to a float, or None."""
    if not texto:
        return None

    # Strip currency symbols and common noise
    texto = re.sub(r'[Rr$€£]', '', texto).replace('à vista', '').strip()

    # Normalize decimal separator: "1.299,90" -> "1299.90", "1299,90" -> "1299.90"
    if ',' in texto and '.' in texto:
        texto = texto.replace('.', '').replace(',', '.')
    elif ',' in texto:
        texto = texto.replace(',', '.')

    # Drop any remaining non-numeric characters (except the dot)
    texto = re.sub(r'[^\d.]', '', texto)

    try:
        return round(float(texto), 2)
    except (ValueError, TypeError):
        return None


def _extrair(soup, seletores, atributo=None):
    """Try each selector in order; return the first non-empty value found."""
    for s in seletores:
        if not s:
            continue
        el = soup.select_one(s)
        if not el:
            continue
        val = el.get(atributo) if atributo else el.get_text(strip=True)
        if val:
            return val
    return None


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

def fetch_page(url, retries=REQUEST_RETRY):
    """Fetch a URL with retries. Returns the response text or None on failure."""
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=DEFAULT_HEADERS, timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            return r.text
        except requests.RequestException as e:
            logger.warning(
                'Falha ao buscar %s (tentativa %d/%d): %s',
                url, attempt + 1, retries, e,
            )
    return None


# ---------------------------------------------------------------------------
# Scraping
# ---------------------------------------------------------------------------

def scrape_produto(produto):
    """
    Scrape a single product.

    `produto` is a dict with at least 'site' and 'url'. Returns a normalized
    record dict, or None if the site is unsupported or fetching/parsing fails.
    """
    site = produto.get('site', '').lower()
    sels = SELETORES.get(site)
    if not sels:
        logger.warning('Site não suportado: %s', site)
        return None

    html = fetch_page(produto['url'])
    if not html:
        return None

    soup = BeautifulSoup(html, 'lxml')

    preco_txt = _extrair(soup, sels['preco'])
    nome_txt = _extrair(soup, sels['nome']) or produto.get('nome')

    return {
        'nome':        nome_txt,
        'preco':       _limpar_preco(preco_txt),
        'url':         produto['url'],
        'site':        site,
        'categoria':   produto.get('categoria', 'Geral'),
        'data_coleta': datetime.now().isoformat(),
    }


def scrape_todos(produtos):
    """Scrape a list of products, dropping any that fail."""
    return [r for p in produtos if (r := scrape_produto(p))]