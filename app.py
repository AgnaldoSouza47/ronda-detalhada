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
    "alertas_disparados": [],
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

catalogo = listar_catalogo() or []
ocorrencias = listar_ocorrencias() or []

if st.session_state.perfil == "ADMIN":
    aba_campo, aba_catalogo, aba_usuarios = st.tabs(
        ["Operação em Campo", "Catálogo de Códigos", "Operadores"]
    )
else:
    aba_campo, aba_catalogo = st.tabs(["Operação em Campo", "Catálogo de Códigos"])
    aba_usuarios = None

# ==========================================
# ABA 1: CAMPO, MAPA E OCORRÊNCIAS
# ==========================================
with aba_campo:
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
        st.session_state.alertas_disparados = []
        st.rerun()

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
            if trecho is not None and 1.0 <= trecho <= 15.0:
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

    if st.session_state.rastreando and tem_sinal_gps:
        for oc in ocorrencias:
            if oc.get("lat") is not None and oc.get("lon") is not None:
                dist_oc = calcular_distancia(
                    lat_atual, lon_atual, float(oc["lat"]), float(oc["lon"])
                )
                if dist_oc <= 10.0:
                    if oc["status"] == "PENDENTE":
                        st.error(
                            f"🚨 **ALERTA DE PENDÊNCIA ({int(dist_oc)}m):** Código"
                            f" **{oc['codigo']}** ({oc['kmVia']}) — {oc['descricaoAcao']}"
                            " AINDA NÃO FOI RESOLVIDO! Cobrar urgência."
                        )
                        if oc["id"] not in st.session_state.alertas_disparados:
                            st.session_state.alertas_disparados.append(oc["id"])
                            st.components.v1.html(
                                """
                                <script>
                                    const ctx = new (window.AudioContext || window.webkitAudioContext)();
                                    const osc = ctx.createOscillator();
                                    osc.type = 'sawtooth';
                                    osc.frequency.setValueAtTime(880, ctx.currentTime);
                                    osc.connect(ctx.destination);
                                    osc.start();
                                    osc.stop(ctx.currentTime + 0.6);
                                </script>
                                """,
                                height=0,
                            )
                    else:
                        st.success(
                            f"✅ **PONTO VERIFICADO ({int(dist_oc)}m):** Código"
                            f" **{oc['codigo']}** ({oc['kmVia']}) consta como"
                            " **CORRIGIDO** pela manutenção."
                        )
    st.subheader("Mapa da Ronda")
    exibir_mapa_leaflet(
        (lat_atual, lon_atual),
        st.session_state.trilha,
        ocorrencias,
        st.session_state.usuario,
    )

    st.subheader("Registrar Ocorrência")
    opcoes_cat = {f"{item['codigo']} - {item['descricao']}": item for item in catalogo}

    selecionado = st.selectbox(
        "Selecione o Código", ["-- Escolha --"] + list(opcoes_cat.keys())
    )
    obs_local = st.text_input("Observação / Referência")

    if st.button("Gravar Ocorrência", type="primary", use_container_width=True):
        if selecionado == "-- Escolha --":
            st.warning("Selecione um código antes de gravar.")
        else:
            item_cat = opcoes_cat[selecionado]
            salvar_ocorrencia(
                {
                    "codigo": item_cat["codigo"],
                    "descricaoAcao": item_cat["descricao"],
                    "observacaoLocal": obs_local.strip(),
                    "kmVia": formatar_km(km_atual),
                    "lat": lat_atual,
                    "lon": lon_atual,
                    "distanciaNoMomento": formatar_distancia(
                        st.session_state.dist_total
                    ),
                    "registradoPor": st.session_state.usuario,
                }
            )
            st.success(
                f"Ocorrência {item_cat['codigo']} registrada no"
                f" {formatar_km(km_atual)}!"
            )
            st.rerun()

    st.markdown("---")
    st.subheader("Ocorrências Registradas")

    col_f1, col_f2, col_f3 = st.columns([2, 3, 2])
    filtro_status = col_f1.selectbox("Status", ["TODOS", "PENDENTE", "CORRIGIDO"])
    busca = col_f2.text_input("Buscar código, descrição ou KM").strip().upper()
    if ocorrencias:
        col_f3.download_button(
            "Exportar CSV",
            data=gerar_csv_ocorrencias(ocorrencias),
            file_name=f"relatorio_ocorrencias_{datetime.now().strftime('%Y-%m-%d')}.csv",
            mime="text/csv",
        )

    for oc in ocorrencias:
        if filtro_status != "TODOS" and oc["status"] != filtro_status:
            continue
        if busca and not (
            busca in oc["codigo"]
            or busca in oc["descricaoAcao"].upper()
            or busca in (oc["kmVia"] or "").upper()
        ):
            continue

        with st.container(border=True):
            c_info, c_acao = st.columns([4, 1])
            c_info.markdown(f"**{oc['codigo']} ({oc['kmVia']})** — `{oc['status']}`")
            c_info.write(f"**Atuação:** {oc['descricaoAcao']}")
            c_info.caption(
                f"Lat/Lon: {oc['lat']:.6f}, {oc['lon']:.6f} | Por:"
                f" {oc['registradoPor']} em {oc['dataRegistro']}"
            )
            if oc["observacaoLocal"]:
                c_info.write(f"**Referência:** {oc['observacaoLocal']}")

            c_acao.link_button(
                "Abrir no Maps",
                f"https://google.com{oc['lat']},{oc['lon']}",
            )
            if oc["status"] != "CORRIGIDO":
                if c_acao.button("Marcar Corrigido", key=f"corr_{oc['id']}"):
                    marcar_como_corrigido(oc["id"], st.session_state.usuario)
                    st.rerun()
# ==========================================
# ABA 2: CATÁLOGO DE CÓDIGOS
# ==========================================
# ==========================================
# ABA 2: CATÁLOGO DE CÓDIGOS
# ==========================================
with aba_catalogo:
    st.subheader("Novo Código")
    with st.form("form_cat", clear_on_submit=True):
        novo_cod = st.text_input("Código (ex: TR01)")
        nova_desc = st.text_input("Descrição da Anomalia")
        if st.form_submit_button("Salvar no Catálogo"):
            if novo_cod and nova_desc:
                adicionar_codigo(novo_cod, nova_desc)
                st.toast("✅ Cadastro realizado!", icon="✅")
                time.sleep(0.8)
                st.rerun()
            else:
                st.warning("Preencha o código e a descrição antes de salvar.")

    st.subheader("Importação em Massa")
    with st.form("form_massa", clear_on_submit=True):
        texto_massa = st.text_area("Cole as linhas no formato: CODIGO; Descrição")
        if st.form_submit_button("Importar Todos os Códigos"):
            qtd = importar_em_massa(texto_massa)
            if qtd > 0:
                st.toast(f"✅ Cadastro realizado! ({qtd} códigos)", icon="✅")
                time.sleep(0.8)
                st.rerun()
            else:
                st.warning("Nenhum código válido encontrado para importar.")

    st.subheader(f"Códigos Cadastrados ({len(catalogo)})")
    for item in catalogo:
        col_item, col_del = st.columns([5, 1])
        col_item.write(f"**{item['codigo']}**: {item['descricao']}")
        if col_del.button("Excluir", key=f"del_{item['id']}"):
            excluir_codigo(item["id"])
            st.toast("🗑️ Código excluído!", icon="🗑️")
            time.sleep(0.6)
            st.rerun()

# ==========================================
# ABA 3: GERENCIAR OPERADORES (APENAS ADMIN)
# ==========================================
if aba_usuarios:
    with aba_usuarios:
        st.subheader("Cadastrar Novo Operador")
        with st.form("form_user", clear_on_submit=True):
            u_nome = st.text_input("Nome Completo (ex: João Silva)")
            u_login = st.text_input("Login de Acesso (ex: joao.silva)")
            u_senha = st.text_input("Senha", type="password")
            u_perfil = st.selectbox("Perfil", ["OPERADOR", "ADMIN"])
            if st.form_submit_button("Cadastrar Operador"):
                if u_nome and u_login and u_senha:
                    try:
                        criar_usuario(u_login, u_nome, u_senha, u_perfil)
                        st.toast(f"✅ Cadastro realizado! ({u_nome})", icon="✅")
                        time.sleep(0.8)
                        st.rerun()
                    except Exception:
                        st.error("Este login já está em uso.")
                else:
                    st.warning("Preencha todos os campos.")

        st.subheader("Operadores Cadastrados")
        for u in listar_usuarios():
            col_u, col_del_u = st.columns([5, 1])
            col_u.write(f"**{u['nome']}** (`{u['login']}`) — {u['perfil']}")
            if u["login"] != "admin":
                if col_del_u.button("Remover", key=f"del_u_{u['id']}"):
                    excluir_usuario(u["id"])
                    st.toast("🗑️ Operador removido!", icon="🗑️")
                    time.sleep(0.6)
                    st.rerun()
