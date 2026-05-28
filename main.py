"""
Application entrypoint.

Initialises the database, starts the background scheduler, then hands off to
Streamlit. The scheduler thread is a daemon, so it exits automatically when
the Streamlit process ends.
"""

import logging
import subprocess
import sys

from config import SCRAPE_INTERVAL_MINUTES
from database import init_db
from scheduler import start_scheduler_thread


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    logger.info('Inicializando banco de dados...')
    init_db()

    logger.info('Iniciando agendador (intervalo: %d min)...', SCRAPE_INTERVAL_MINUTES)
    start_scheduler_thread(SCRAPE_INTERVAL_MINUTES)

    logger.info('Iniciando interface Streamlit...')
    result = subprocess.run(
        [sys.executable, '-m', 'streamlit', 'run', 'app.py', '--server.headless=true'],
    )

    if result.returncode != 0:
        logger.error('Streamlit encerrou com código %d.', result.returncode)
        sys.exit(result.returncode)


if __name__ == '__main__':
    main()