"""
Alerts and WhatsApp notification module.

Checks active price alerts against the latest scraped prices and sends
WhatsApp messages when a threshold is crossed, respecting a cooldown period.
"""

import logging
import time

import pywhatkit

from config import WHATSAPP_PHONE, WHATSAPP_ENABLED
from database import get_alertas, get_ultimo_preco, get_preco_anterior


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

COOLDOWN = 6 * 3600  # Minimum seconds between alerts for the same product

_ultimo_envio: dict[str, float] = {}  # nome -> last sent timestamp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _pode_enviar(nome: str) -> bool:
    """Return True if enough time has passed since the last alert for `nome`."""
    return time.time() - _ultimo_envio.get(nome, 0) >= COOLDOWN


def _formatar_msg_alerta(nome: str, reg: dict, ant: dict | None) -> str:
    """Build the price-alert WhatsApp message."""
    linhas = [
        '🔔 ALERTA DE PREÇO!',
        nome,
    ]
    if ant and ant.get('preco'):
        linhas.append(f'Anterior: R$ {ant["preco"]:.2f}')
    linhas.append(f'Atual: R$ {reg["preco"]:.2f}')
    linhas.append(reg['url'])
    return '\n'.join(linhas)


def _formatar_msg_manual(nome: str, preco: float, url: str, site: str) -> str:
    """Build the on-demand price WhatsApp message."""
    return '\n'.join([
        '📋 Preço sob demanda',
        nome,
        f'R$ {preco:.2f}',
        site,
        url,
    ])


# ---------------------------------------------------------------------------
# WhatsApp delivery
# ---------------------------------------------------------------------------

def enviar_whatsapp(numero: str, mensagem: str) -> bool:
    """
    Send a WhatsApp message via pywhatkit.

    Returns True on success, False if disabled or on error.
    """
    if not WHATSAPP_ENABLED:
        return False
    try:
        pywhatkit.sendwhatmsg_instantly(
            f'+{numero}',
            mensagem,
            wait_time=15,
            tab_close=True,
        )
        return True
    except Exception as e:
        logger.error('Falha ao enviar WhatsApp para %s: %s', numero, e)
        return False


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def enviar_preco_manual(nome: str, preco: float, url: str, site: str) -> dict:
    """Send a one-off price lookup result via WhatsApp. Returns a status dict."""
    msg = _formatar_msg_manual(nome, preco, url, site)
    return {
        'nome':      nome,
        'enviado':   enviar_whatsapp(WHATSAPP_PHONE, msg),
        'mensagem':  msg,
    }


def verificar_alertas() -> list[dict]:
    """
    Check all active alerts against the latest prices and fire notifications.

    Respects the COOLDOWN period so the same product is not notified repeatedly.
    Returns a list of triggered alert dicts.
    """
    disparados = []

    for alerta in get_alertas(ativos_apenas=True):
        nome = alerta['nome']
        limite = alerta['limite']

        reg = get_ultimo_preco(nome)
        if not reg or not reg.get('preco'):
            continue

        if reg['preco'] <= limite and _pode_enviar(nome):
            ant = get_preco_anterior(nome)
            msg = _formatar_msg_alerta(nome, reg, ant)

            if enviar_whatsapp(WHATSAPP_PHONE, msg):
                _ultimo_envio[nome] = time.time()
                disparados.append({'nome': nome, 'preco_atual': reg['preco']})
                logger.info(
                    'Alerta disparado para "%s" — R$ %.2f (limite R$ %.2f)',
                    nome, reg['preco'], limite,
                )

    return disparados