"""
Streamlit dashboard for the price tracker — "Terminal" edition.

A dark, fintech-inspired interface with a mint accent, monospace numerics,
glowing metric cards and matching Plotly charts.

Pages:
  - Dashboard  : overview metrics, per-product WhatsApp dispatch, bar chart
  - Histórico  : filtered price history with line chart and CSV export
  - Alertas    : create/toggle/delete price alerts
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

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
from config import DEFAULT_ALERT_LIMITS


# ---------------------------------------------------------------------------
# Design tokens
# ---------------------------------------------------------------------------

INK        = '#0B0F14'   # page background
SURFACE    = '#141A22'   # cards / panels
SURFACE_2  = '#1B232D'   # raised elements
BORDER     = '#232D38'
TEXT       = '#E8EDF2'
TEXT_MUTED = '#8A97A6'
ACCENT     = '#34D399'   # mint — primary accent
DANGER     = '#F87171'

CHART_SEQUENCE = ['#34D399', '#60A5FA', '#FBBF24', '#F87171', '#A78BFA', '#22D3EE']


# ---------------------------------------------------------------------------
# App config & one-time setup
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title='PriceTerminal',
    page_icon='◆',
    layout='wide',
    initial_sidebar_state='expanded',
)

if 'db_init' not in st.session_state:
    init_db()
    st.session_state['db_init'] = True


# ---------------------------------------------------------------------------
# Global styling
# ---------------------------------------------------------------------------

def inject_css():
    st.markdown(f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Manrope:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');

      :root {{
        --ink: {INK};
        --surface: {SURFACE};
        --surface-2: {SURFACE_2};
        --border: {BORDER};
        --text: {TEXT};
        --muted: {TEXT_MUTED};
        --accent: {ACCENT};
        --danger: {DANGER};
      }}

      /* Base */
      .stApp {{
        background:
          radial-gradient(900px 500px at 85% -10%, rgba(52,211,153,0.08), transparent 60%),
          radial-gradient(700px 400px at 0% 0%, rgba(96,165,250,0.06), transparent 55%),
          var(--ink);
        color: var(--text);
        font-family: 'Manrope', sans-serif;
      }}
      .block-container {{ padding-top: 2.2rem; max-width: 1280px; }}

      /* Headings */
      h1, h2, h3, h4 {{
        font-family: 'Bricolage Grotesque', sans-serif !important;
        letter-spacing: -0.02em;
        color: var(--text) !important;
      }}
      h1 {{ font-weight: 800 !important; font-size: 2.4rem !important; }}

      /* Numbers everywhere read as data */
      [data-testid="stMetricValue"], .mono {{
        font-family: 'JetBrains Mono', monospace !important;
        font-variant-numeric: tabular-nums;
      }}

      /* Metric cards */
      [data-testid="stMetric"] {{
        background: linear-gradient(160deg, var(--surface-2), var(--surface));
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 18px 20px;
        position: relative;
        overflow: hidden;
        transition: transform .18s ease, border-color .18s ease;
      }}
      [data-testid="stMetric"]::before {{
        content: ''; position: absolute; inset: 0 auto 0 0; width: 3px;
        background: linear-gradient(var(--accent), transparent);
      }}
      [data-testid="stMetric"]:hover {{
        transform: translateY(-3px);
        border-color: var(--accent);
      }}
      [data-testid="stMetricLabel"] p {{
        color: var(--muted) !important;
        text-transform: uppercase; letter-spacing: .14em; font-size: .72rem !important;
        font-weight: 600;
      }}
      [data-testid="stMetricValue"] {{ color: var(--text) !important; font-size: 2rem !important; }}

      /* Sidebar */
      [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #0E141B, #0A0E13);
        border-right: 1px solid var(--border);
      }}
      [data-testid="stSidebar"] .stRadio label {{
        font-weight: 600; color: var(--muted);
      }}

      /* Buttons */
      .stButton > button {{
        background: var(--surface-2);
        color: var(--text);
        border: 1px solid var(--border);
        border-radius: 10px;
        font-weight: 600;
        transition: all .15s ease;
      }}
      .stButton > button:hover {{
        border-color: var(--accent);
        color: var(--accent);
        box-shadow: 0 0 0 3px rgba(52,211,153,0.12);
      }}
      .stDownloadButton > button {{
        background: var(--accent); color: #06281F; border: none; font-weight: 700;
        border-radius: 10px;
      }}
      .stDownloadButton > button:hover {{ filter: brightness(1.08); }}

      /* Form submit -> primary accent */
      [data-testid="stFormSubmitButton"] > button {{
        background: var(--accent); color: #06281F; border: none; font-weight: 700;
      }}

      /* Inputs */
      .stTextInput input, .stNumberInput input {{
        background: var(--surface) !important;
        border: 1px solid var(--border) !important;
        color: var(--text) !important;
        border-radius: 10px !important;
      }}
      .stTextInput input:focus, .stNumberInput input:focus {{
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 3px rgba(52,211,153,0.12) !important;
      }}

      /* Dataframe */
      [data-testid="stDataFrame"] {{
        border: 1px solid var(--border); border-radius: 14px; overflow: hidden;
      }}

      /* Product / alert rows */
      .row-card {{
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 14px 18px;
        display: flex; flex-direction: column; gap: 4px;
        transition: border-color .15s ease, transform .15s ease;
      }}
      .row-card:hover {{ border-color: var(--accent); transform: translateX(2px); }}
      .row-name {{ font-weight: 600; font-size: .98rem; }}
      .row-price {{
        font-family: 'JetBrains Mono', monospace; font-weight: 700;
        color: var(--accent); font-size: 1.1rem;
      }}
      .row-meta {{ color: var(--muted); font-size: .78rem; letter-spacing: .03em; }}

      /* Status pills */
      .pill {{
        display: inline-flex; align-items: center; gap: 6px;
        font-size: .68rem; font-weight: 700; letter-spacing: .06em;
        padding: 2px 9px; border-radius: 999px; text-transform: uppercase;
        vertical-align: middle;
      }}
      .pill-on  {{ background: rgba(52,211,153,0.14); color: var(--accent); }}
      .pill-off {{ background: rgba(248,113,113,0.14); color: var(--danger); }}
      .dot {{ width: 6px; height: 6px; border-radius: 50%; background: currentColor;
              box-shadow: 0 0 8px currentColor; }}

      /* Tagline under title */
      .tagline {{ color: var(--muted); font-size: .95rem; margin-top: -.4rem; margin-bottom: 1.6rem; }}

      /* Hide Streamlit chrome */
      #MainMenu, footer, header {{ visibility: hidden; }}
    </style>
    """, unsafe_allow_html=True)


def section_title(title: str, subtitle: str = ''):
    st.markdown(f"# {title}")
    if subtitle:
        st.markdown(f"<div class='tagline'>{subtitle}</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def fmt(v) -> str:
    """Format a float as Brazilian currency, or '—' for falsy values."""
    return f'R$ {v:,.2f}' if v else '—'


def style_fig(fig: go.Figure) -> go.Figure:
    """Apply the terminal theme to a Plotly figure."""
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Manrope, sans-serif', color=TEXT, size=13),
        title=dict(font=dict(family='Bricolage Grotesque, sans-serif', size=18)),
        margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(
            bgcolor='rgba(0,0,0,0)',
            bordercolor=BORDER, borderwidth=1,
            font=dict(color=TEXT_MUTED),
        ),
        colorway=CHART_SEQUENCE,
        hoverlabel=dict(
            bgcolor=SURFACE_2, bordercolor=BORDER,
            font=dict(family='JetBrains Mono, monospace', color=TEXT),
        ),
    )
    fig.update_xaxes(gridcolor=BORDER, zerolinecolor=BORDER, linecolor=BORDER)
    fig.update_yaxes(gridcolor=BORDER, zerolinecolor=BORDER, linecolor=BORDER)
    return fig


# ---------------------------------------------------------------------------
# Page: Dashboard
# ---------------------------------------------------------------------------

def pagina_dashboard():
    section_title('Produtos Monitorados',
                  'Visão geral dos preços coletados em tempo quase real.')

    produtos = get_produtos_monitorados()
    if not produtos:
        st.info('Sem dados ainda. Rode `seed_data.py` ou aguarde a próxima coleta.')
        return

    df = pd.DataFrame(produtos)

    # Summary metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Produtos',     len(df))
    c2.metric('Sites',        df['site'].nunique())
    c3.metric('Categorias',   df['categoria'].nunique())
    c4.metric('Preço médio',  fmt(df['ultimo_preco'].mean()))

    st.markdown('<br>', unsafe_allow_html=True)

    # Two-column layout: product list + chart
    left, right = st.columns([1, 1], gap='large')

    with left:
        st.markdown('#### Catálogo')
        for i, row in df.iterrows():
            card, btn = st.columns([5, 1], vertical_alignment='center')
            with card:
                st.markdown(f"""
                  <div class="row-card">
                    <span class="row-name">{row['nome']}</span>
                    <span class="row-price">{fmt(row['ultimo_preco'])}</span>
                    <span class="row-meta">{str(row['site']).upper()} · {row['categoria']}</span>
                  </div>
                """, unsafe_allow_html=True)
            if btn.button('Enviar', key=f'wa_{i}', help='Enviar preço por WhatsApp'):
                res = enviar_preco_manual(
                    row['nome'], row['ultimo_preco'], row['url'], row['site']
                )
                st.toast('Preço enviado por WhatsApp.' if res['enviado']
                         else 'WhatsApp desabilitado nas configurações.')

    with right:
        st.markdown('#### Comparativo de preços')
        fig = px.bar(
            df.sort_values('ultimo_preco', ascending=True),
            x='ultimo_preco', y='nome', color='site', orientation='h',
            labels={'ultimo_preco': 'Preço (R$)', 'nome': ''},
        )
        fig.update_traces(marker_line_width=0)
        st.plotly_chart(style_fig(fig), use_container_width=True)


# ---------------------------------------------------------------------------
# Page: Histórico
# ---------------------------------------------------------------------------

def pagina_historico():
    section_title('Histórico de Preços',
                  'Acompanhe a evolução e identifique a melhor janela de compra.')

    f1, f2 = st.columns([2, 1])
    nome = f1.text_input('Filtrar produto', placeholder='ex.: SSD, Monitor, RTX...')
    dias = f2.slider('Período (dias)', min_value=1, max_value=365, value=30)

    regs = get_historico(nome or None, dias)
    if not regs:
        st.info('Nenhum registro encontrado para os filtros selecionados.')
        return

    df = pd.DataFrame(regs)
    df['data_coleta'] = pd.to_datetime(df['data_coleta'])

    # Quick stats
    c1, c2, c3 = st.columns(3)
    c1.metric('Menor preço', fmt(df['preco'].min()))
    c2.metric('Maior preço', fmt(df['preco'].max()))
    c3.metric('Registros',   len(df))

    st.markdown('<br>', unsafe_allow_html=True)

    fig = px.line(
        df, x='data_coleta', y='preco', color='nome',
        labels={'data_coleta': 'Data', 'preco': 'Preço (R$)', 'nome': 'Produto'},
    )
    fig.update_traces(line=dict(width=2.5), mode='lines')
    st.plotly_chart(style_fig(fig), use_container_width=True)

    with st.expander('Ver tabela de registros'):
        st.dataframe(df, use_container_width=True, hide_index=True)

    st.download_button(
        label='⬇  Exportar CSV',
        data=df.to_csv(index=False),
        file_name='historico.csv',
        mime='text/csv',
    )


# ---------------------------------------------------------------------------
# Page: Alertas
# ---------------------------------------------------------------------------

def pagina_alertas():
    section_title('Alertas de Preço',
                  'Seja avisado no WhatsApp quando um produto cruzar seu limite.')

    new, default = st.columns([2, 1], gap='large')

    with new:
        st.markdown('#### Novo alerta')
        with st.form('form_alerta', clear_on_submit=True):
            nome   = st.text_input('Produto')
            limite = st.number_input('Preço limite (R$)', min_value=0.01, step=10.0)
            if st.form_submit_button('Salvar alerta', use_container_width=True) and nome:
                insert_alerta(nome, limite)
                st.rerun()

    with default:
        st.markdown('#### Atalho')
        st.caption('Carregue os limites pré-configurados do projeto.')
        if st.button('Carregar limites padrão', use_container_width=True):
            for n, l in DEFAULT_ALERT_LIMITS.items():
                insert_alerta(n, l)
            st.rerun()

    st.markdown('<br>', unsafe_allow_html=True)
    st.markdown('#### Alertas cadastrados')

    alertas = get_alertas()
    if not alertas:
        st.info('Nenhum alerta cadastrado ainda.')
        return

    for a in alertas:
        ativo = bool(a['ativo'])
        pill = ('<span class="pill pill-on"><span class="dot"></span>Ativo</span>'
                if ativo else
                '<span class="pill pill-off"><span class="dot"></span>Pausado</span>')

        info, c_toggle, c_del = st.columns([6, 1.4, 1.4], vertical_alignment='center')
        with info:
            st.markdown(f"""
              <div class="row-card">
                <span class="row-name">{a['nome']} &nbsp; {pill}</span>
                <span class="row-meta">Limite: <span class="mono">{fmt(a['limite'])}</span></span>
              </div>
            """, unsafe_allow_html=True)
        if c_toggle.button('Pausar' if ativo else 'Ativar', key=f"t_{a['id']}",
                           use_container_width=True):
            toggle_alerta(a['id'])
            st.rerun()
        if c_del.button('Excluir', key=f"d_{a['id']}", use_container_width=True):
            delete_alerta(a['id'])
            st.rerun()


# ---------------------------------------------------------------------------
# Shell
# ---------------------------------------------------------------------------

PAGINAS = {
    'Dashboard': pagina_dashboard,
    'Histórico': pagina_historico,
    'Alertas':   pagina_alertas,
}


def main():
    inject_css()

    with st.sidebar:
        st.markdown(
            "<h2 style='font-family:Bricolage Grotesque;color:#34D399;"
            "letter-spacing:-.03em;margin-bottom:0;'>◆ PriceTerminal</h2>"
            "<div class='row-meta' style='margin-bottom:1.4rem;'>"
            "monitor &amp; alerta de preços</div>",
            unsafe_allow_html=True,
        )
        escolha = st.radio('Navegação', list(PAGINAS.keys()),
                           label_visibility='collapsed')

    PAGINAS[escolha]()


main()