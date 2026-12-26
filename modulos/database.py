import hashlib
from datetime import datetime

import streamlit as st
from supabase import Client, create_client

from modulos.database import catalogo


@st.cache_resource
def iniciar_supabase() -> Client:
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


supabase = iniciar_supabase()


def hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode()).hexdigest()


def verificar_login(login: str, senha: str):
    res = (
        supabase.table("usuarios")
        .select("nome, perfil")
        .eq("login", login.strip().lower())
        .eq("senha_hash", hash_senha(senha))
        .execute()
    )
    return res.data[0] if res.data else None


# --- USUÁRIOS / OPERADORES ---
def listar_usuarios():
    return (
        supabase.table("usuarios")
        .select("id, login, nome, perfil")
        .order("nome")
        .execute()
        .data
    )


def criar_usuario(login: str, nome: str, senha: str, perfil: str = "OPERADOR"):
    supabase.table("usuarios").insert(
        {
            "login": login.strip().lower(),
            "nome": nome.strip(),
            "senha_hash": hash_senha(senha),
            "perfil": perfil,
        }
    ).execute()


def excluir_usuario(user_id: int):
    supabase.table("usuarios").delete().eq("id", user_id).execute()


# --- CATÁLOGO ---
def listar_catalogo():
    return supabase.table("catalogo_codigos").select("*").order("codigo").execute().data


def adicionar_codigo(codigo: str, descricao: str):
    supabase.table("catalogo_codigos").insert(
        {"codigo": codigo.strip().upper(), "descricao": descricao.strip()}
    ).execute()


def importar_em_massa(texto_linhas: str) -> int:
    registros = []
    for linha in texto_linhas.strip().split("\n"):
        if ";" in linha:
            partes = linha.split(";")
            codigo = partes[0].strip().upper()
            descricao = ";".join(partes[1:]).strip()
            if codigo and descricao:
                registros.append({"codigo": codigo, "descricao": descricao})
    if registros:
        supabase.table("catalogo_codigos").insert(registros).execute()
    return len(registros)


def excluir_codigo(doc_id: int):
    supabase.table("catalogo_codigos").delete().eq("id", doc_id).execute()


# --- OCORRÊNCIAS ---
def listar_ocorrencias():
    return (
        supabase.table("ocorrencias_gps")
        .select("*")
        .order("id", desc=True)
        .execute()
        .data
    )


def salvar_ocorrencia(dados: dict):
    supabase.table("ocorrencias_gps").insert(
        {
            "codigo": dados["codigo"],
            "descricaoAcao": dados["descricaoAcao"],
            "observacaoLocal": dados["observacaoLocal"],
            "kmVia": dados["kmVia"],
            "lat": dados["lat"],
            "lon": dados["lon"],
            "distanciaNoMomento": dados["distanciaNoMomento"],
            "status": "PENDENTE",
            "registradoPor": dados["registradoPor"],
            "dataRegistro": datetime.now().strftime("%d/%m/%Y, %H:%M:%S"),
        }
    ).execute()


def marcar_como_corrigido(doc_id: int, nome_usuario: str):
    supabase.table("ocorrencias_gps").update(
        {
            "status": "CORRIGIDO",
            "corrigidoEm": datetime.now().strftime("%d/%m/%Y, %H:%M:%S"),
            "corrigidoPor": nome_usuario,
        }
    ).eq("id", doc_id).execute()


def alterar_senha(login: str, senha_atual: str, nova_senha: str) -> bool:
    login_limpo = login.strip().lower()
    res = (
        supabase.table("usuarios")
        .select("id")
        .eq("login", login_limpo)
        .eq("senha_hash", hash_senha(senha_atual))
        .execute()
    )
    if res.data:
        supabase.table("usuarios").update({"senha_hash": hash_senha(nova_senha)}).eq(
            "login", login_limpo
        ).execute()
        return True
    return False
