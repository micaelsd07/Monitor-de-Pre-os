"""
Streamlit dashboard for the price tracker.

Pages:
  - Dashboard  : overview metrics, per-product WhatsApp dispatch, bar chart
  - Histórico  : filtered price history with line chart and CSV export
  - Alertas    : create/toggle/delete price alerts
"""

import streamlit as st
import pandas as pd
import plotly.express as px

from database import (
    init_db,
    get_produtos_monitorados,
    get_historico,
    get_alertas,
    insert_alerta,
    delete_alerta,
    toggle_alerta,
)
from alerts import enviar_preco_manual
from config import DEFAULT_ALERT_LIMITS, WHATSAPP_ENABLED


# ---------------------------------------------------------------------------
# App config & one-time setup
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title='Coletor de Preços',
    page_icon='🛒',
    layout='wide',
)

if 'db_init' not in st.session_state:
    init_db()
    st.session_state['db_init'] = True


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def fmt(v) -> str:
    """Format a float as Brazilian currency, or '—' for falsy values."""
    return f'R$ {v:,.2f}' if v else '—'


# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------

PAGINAS = ['🏠 Dashboard', '📈 Histórico', '🔔 Alertas']
pagina = st.sidebar.radio('', PAGINAS)


# ---------------------------------------------------------------------------
# Page: Dashboard
# ---------------------------------------------------------------------------

def pagina_dashboard():
    st.title('Produtos Monitorados')

    produtos = get_produtos_monitorados()
    if not produtos:
        st.info('Sem dados. Rode seed_data.py ou aguarde a próxima coleta.')
        return

    df = pd.DataFrame(produtos)

    # Summary metrics
    c1, c2, c3 = st.columns(3)
    c1.metric('Produtos',   len(df))
    c2.metric('Sites',      df['site'].nunique())
    c3.metric('Categorias', df['categoria'].nunique())

    # Product table
    st.dataframe(
        df[['nome', 'ultimo_preco', 'site', 'categoria', 'ultima_coleta']],
        use_container_width=True,
        hide_index=True,
    )

    # Per-product WhatsApp send buttons
    st.subheader('Enviar preço por WhatsApp')
    for i, row in df.iterrows():
        col1, col2 = st.columns([5, 1])
        col1.write(f"{row['nome']} — {fmt(row['ultimo_preco'])}")
        if col2.button('📲 WhatsApp', key=f'wa_{i}'):
            res = enviar_preco_manual(
                row['nome'], row['ultimo_preco'], row['url'], row['site']
            )
            st.toast('Enviado!' if res['enviado'] else 'WhatsApp desabilitado.')

    # Price bar chart
    fig = px.bar(
        df,
        x='nome',
        y='ultimo_preco',
        color='site',
        labels={'ultimo_preco': 'Último Preço (R$)', 'nome': 'Produto'},
        title='Preços por Produto',
    )
    st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# Page: Histórico
# ---------------------------------------------------------------------------

def pagina_historico():
    st.title('Histórico de Preços')

    nome = st.text_input('Filtrar produto')
    dias = st.slider('Período (dias)', min_value=1, max_value=365, value=30)

    regs = get_historico(nome or None, dias)
    if not regs:
        st.info('Nenhum registro encontrado para os filtros selecionados.')
        return

    df = pd.DataFrame(regs)
    df['data_coleta'] = pd.to_datetime(df['data_coleta'])

    st.plotly_chart(
        px.line(
            df,
            x='data_coleta',
            y='preco',
            color='nome',
            labels={'data_coleta': 'Data', 'preco': 'Preço (R$)'},
            title='Evolução de Preços',
        ),
        use_container_width=True,
    )

    st.dataframe(df, use_container_width=True, hide_index=True)

    st.download_button(
        label='⬇️ Exportar CSV',
        data=df.to_csv(index=False),
        file_name='historico.csv',
        mime='text/csv',
    )


# ---------------------------------------------------------------------------
# Page: Alertas
# ---------------------------------------------------------------------------

def pagina_alertas():
    st.title('Alertas de Preço')

    # Create / update alert
    with st.form('form_alerta'):
        nome   = st.text_input('Produto')
        limite = st.number_input('Preço limite (R$)', min_value=0.01, step=10.0)
        if st.form_submit_button('Salvar') and nome:
            insert_alerta(nome, limite)
            st.rerun()

    if st.button('Carregar limites padrão'):
        for n, l in DEFAULT_ALERT_LIMITS.items():
            insert_alerta(n, l)
        st.rerun()

    # Alert list
    st.subheader('Alertas cadastrados')
    alertas = get_alertas()
    if not alertas:
        st.info('Nenhum alerta cadastrado.')
        return

    for a in alertas:
        status = '🟢' if a['ativo'] else '🔴'
        c1, c2, c3, c4 = st.columns([4, 2, 1, 1])
        c1.write(f"{status} {a['nome']}")
        c2.write(fmt(a['limite']))
        if c3.button('⏸️', key=f"t_{a['id']}", help='Ativar / pausar'):
            toggle_alerta(a['id'])
            st.rerun()
        if c4.button('🗑️', key=f"d_{a['id']}", help='Excluir alerta'):
            delete_alerta(a['id'])
            st.rerun()


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

if pagina == PAGINAS[0]:
    pagina_dashboard()
elif pagina == PAGINAS[1]:
    pagina_historico()
elif pagina == PAGINAS[2]:
    pagina_alertas()