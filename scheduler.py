"""
Scheduler module for periodic price scraping.

Runs the scrape → store → alert pipeline on a background daemon thread,
firing immediately on startup and then on the configured interval.
"""

import logging
import threading
import time

import schedule

from config import PRODUCTS, SCRAPE_INTERVAL_MINUTES
from scraper import scrape_todos
from database import insert_precos_batch
from alerts import verificar_alertas


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Job
# ---------------------------------------------------------------------------

def _job():
    """Single pipeline run: scrape all products, persist results, check alerts."""
    logger.info('Iniciando coleta de preços...')

    resultados = scrape_todos(PRODUCTS)
    if resultados:
        insert_precos_batch(resultados)
        logger.info('%d produto(s) coletado(s) e salvos.', len(resultados))
    else:
        logger.warning('Nenhum produto coletado nesta rodada.')

    verificar_alertas()


# ---------------------------------------------------------------------------
# Scheduler
# ---------------------------------------------------------------------------

def _loop():
    """Blocking loop that drives the schedule; runs on the background thread."""
    while True:
        schedule.run_pending()
        time.sleep(1)


def start_scheduler_thread(intervalo: int = SCRAPE_INTERVAL_MINUTES) -> threading.Thread:
    """
    Start the scheduler on a background daemon thread.

    Runs the job immediately on startup, then every `intervalo` minutes.
    Returns the thread so callers can join or inspect it if needed.
    """
    logger.info(
        'Agendando coleta a cada %d minuto(s). Executando coleta inicial...',
        intervalo,
    )

    _job()  # Immediate run on startup

    schedule.every(intervalo).minutes.do(_job)

    t = threading.Thread(target=_loop, daemon=True, name='scheduler')
    t.start()

    logger.info('Thread do agendador iniciada (id=%d).', t.ident)
    return t