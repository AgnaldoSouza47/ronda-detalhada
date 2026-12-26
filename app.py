import time
from datetime import datetime

import streamlit as st
from streamlit_autorefresh import st_autorefresh
from streamlit_js_eval import get_geolocation

from modulos.database import (
    adicionar_codigo,
    alterar_senha,
    criar_usuario,
    excluir_codigo,
    excluir_usuario,
    importar_em_massa,
    listar_catalogo,
    listar_ocorrencias,
    listar_usuarios,
    marcar_como_corrigido,
    salvar_ocorrencia,
    verificar_login,
)
from modulos.mapa import exibir_mapa_leaflet
from modulos.relatorios import gerar_csv_ocorrencias
from modulos.utils import (
    calcular_distancia,
    formatar_distancia,
    formatar_km,
    formatar_tempo,
    obter_km_atual,
)

st.set_page_config(page_title="Ronda Sensitive - GPS", layout="wide")
for chave, valor in {
    "usuario": None,
    "login": None,
    "perfil": "OPERADOR",
    "rastreando": False,
    "dist_total": 0.0,
    "ultimo_ponto": None,
    "inicio_ts": None,
    "trilha": [],
}.items():
    if chave not in st.session_state:
        st.session_state[chave] = valor
# --- TELA DE LOGIN ---
if not st.session_state.usuario:
    st.title("Ronda Sensitive - GPS")
    with st.form("form_login"):
        login = st.text_input("Usuário")
        senha = st.text_input("Senha", type="password")
        if st.form_submit_button("Entrar no Sistema", type="primary"):
            dados_user = verificar_login(login, senha)
            if dados_user:
                st.session_state.usuario = dados_user["nome"]
                st.session_state.login = login.strip().lower()
                st.session_state.perfil = dados_user.get("perfil", "OPERADOR")
                st.rerun()
            else:
                st.error("Usuário ou senha inválidos.")
    st.stop()
# --- MENU LATERAL: ALTERAR SENHA ---

with st.sidebar.expander("🔑 Alterar Minha Senha"):
    s_atual = st.text_input("Senha atual", type="password", key="s_atual")
    s_nova = st.text_input("Nova senha", type="password", key="s_nova")
    s_conf = st.text_input("Confirmar nova senha", type="password", key="s_conf")
    if st.button("Salvar Nova Senha"):
        if not s_atual or not s_nova or not s_conf:
            st.warning("Preencha todos os campos.")
        elif s_nova != s_conf:
            st.error("As novas senhas não coincidem.")
        else:
            if alterar_senha(st.session_state.login, s_atual, s_nova):
                st.success("Senha alterada com sucesso!")
            else:
                st.error("Senha atual incorreta.")
# --- CABEÇALHO ---
col_user, col_sair = st.columns([5, 1])
col_user.markdown(
    f"### Ronda Sensitive - GPS\nOperador: **{st.session_state.usuario}**"
)
if col_sair.button("Sair"):
    st.session_state.usuario = None
    st.session_state.login = None
    st.rerun()
if st.session_state.perfil == "ADMIN":
    aba_campo, aba_catalogo, aba_usuarios = st.tabs(
        ["Operação em Campo", "Catálogo de Códigos", "Operadores"]
    )
else:
    aba_campo, aba_catalogo = st.tabs(["Operação em Campo", "Catálogo de Códigos"])
    aba_usuarios = None

# ABA 1: CAMPO, MAPA E OCORRÊNCIAS
  # 1. Faz o relógio e o GPS atualizarem sozinhos a cada 3 segundos durante a ronda
    if st.session_state.rastreando:
       st_autorefresh(interval=3000, key="timer_ronda")

       st.subheader("Controle de Percurso")
       c1, c2, c3 = st.columns(3)
       km_inicial = c1.number_input(
      "KM Inicial",
      value=0.0,
      step=0.1,
      format="%.3f",
      disabled=st.session_state.rastreando,
  )
       sentido_via = c2.selectbox(
      "Sentido da Via",
      [1, -1],
      format_func=lambda x: "Crescente (+)" if x == 1 else "Decrescente (-)",
      disabled=st.session_state.rastreando,
  )
    b1, b2, b3 = c3.columns(3)
    if b1.button(
      "Iniciar / Retomar", type="primary", disabled=st.session_state.rastreando
  ):
     st.session_state.rastreando = True
    if not st.session_state.inicio_ts:
      st.session_state.inicio_ts = time.time()
    st.rerun()
    if b2.button("Pausar", disabled=not st.session_state.rastreando):
     st.session_state.rastreando = False
    st.session_state.ultimo_ponto = None
    st.rerun()
    if b3.button("Finalizar"):
     st.session_state.rastreando = False
    st.session_state.dist_total = 0.0
    st.session_state.ultimo_ponto = None
    st.session_state.inicio_ts = None
    st.session_state.trilha = []
    st.rerun()

  # 2. Captura o GPS somente quando rastreando
    loc = (
      get_geolocation(component_key="gps_ronda")
      if st.session_state.rastreando
      else None
  )

    tem_sinal_gps = (
      isinstance(loc, dict)
      and "coords" in loc
      and loc["coords"].get("latitude") is not None
  )

    lat_gps = loc["coords"]["latitude"] if tem_sinal_gps else -23.185700
    lon_gps = loc["coords"]["longitude"] if tem_sinal_gps else -46.897800

    if st.session_state.rastreando and not tem_sinal_gps:
     st.warning(
        "📡 Aguardando sinal real do GPS... Permita a localização no navegador"
        " e aguarde alguns segundos."
    )

     with st.expander("Ajuste Manual de Coordenadas (Opcional)"):
      col_lat, col_lon = st.columns(2)
     lat_atual = col_lat.number_input(
        "Latitude", value=float(lat_gps), format="%.6f"
    )
    lon_atual = col_lon.number_input(
        "Longitude", value=float(lon_gps), format="%.6f"
    )

  # 3. Só começa a contar metros quando o GPS REAL responder (ignora a coordenada padrão)
    if st.session_state.rastreando and tem_sinal_gps:
     if st.session_state.ultimo_ponto is None:
      st.session_state.ultimo_ponto = (lat_atual, lon_atual)
      st.session_state.trilha.append((lat_atual, lon_atual))
    else:
      trecho = calcular_distancia(
          st.session_state.ultimo_ponto[0],
          st.session_state.ultimo_ponto[1],
          lat_atual,
          lon_atual,
      )
      if 1.5 <= trecho <= 30.0:
        st.session_state.dist_total += trecho
        st.session_state.ultimo_ponto = (lat_atual, lon_atual)
        st.session_state.trilha.append((lat_atual, lon_atual))

    km_atual = obter_km_atual(km_inicial, st.session_state.dist_total, sentido_via)
    tempo_decorrido = (
      int(time.time() - st.session_state.inicio_ts)
      if st.session_state.inicio_ts
      else 0
  )

    m1, m2, m3 = st.columns(3)
    m1.metric("KM Atual", formatar_km(km_atual))
    m2.metric("Distância", formatar_distancia(st.session_state.dist_total))
    m3.metric("Tempo", formatar_tempo(tempo_decorrido))

import streamlit.components.v1 as components

