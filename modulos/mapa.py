import json
import math

import folium
import streamlit.components.v1 as components
from streamlit_folium import st_folium


def exibir_mapa_leaflet(posicao_atual, trilha, ocorrencias, usuario):
  lat, lon = posicao_atual
  # ESTA É A LINHA QUE CRIA O MAPA:
  mapa = folium.Map(location=[lat, lon], zoom_start=18, control_scale=True)

  # Adiciona a visão de satélite para visualizar os trilhos
  folium.TileLayer(
      tiles="https://arcgisonline.com{z}/{y}/{x}",
      attr="Esri",
      name="Satélite (Trilhos)",
      overlay=False,
      control=True,
  ).add_to(mapa)
  folium.LayerControl().add_to(mapa)

  # Marca o ponto inicial da ronda (Verde)
  if trilha and len(trilha) > 0:
    folium.Marker(
        location=trilha[0],
        popup="Ponto Inicial da Ronda",
        tooltip="Início",
        icon=folium.Icon(color="green", icon="play", prefix="fa"),
    ).add_to(mapa)

    # Desenha a linha do trajeto percorrido
    if len(trilha) > 1:
      folium.PolyLine(
          locations=trilha, color="#2563EB", weight=5, opacity=0.85
      ).add_to(mapa)

  # Marca sua posição atual exata (Azul)
  folium.Marker(
      location=[lat, lon],
      popup=f"Operador: {usuario}",
      tooltip="Sua Posição Atual",
      icon=folium.Icon(color="blue", icon="crosshairs", prefix="fa"),
  ).add_to(mapa)

  # Marca as ocorrências registradas
  for oc in ocorrencias:
    if oc.get("lat") is not None and oc.get("lon") is not None:
      cor_pino = "red" if oc.get("status") != "CORRIGIDO" else "lightgray"
      folium.Marker(
          location=[float(oc["lat"]), float(oc["lon"])],
          popup=(
              f"<b>{oc['codigo']} ({oc['kmVia']})</b><br>"
              f"{oc['descricaoAcao']}<br>"
              f"<i>{oc.get('observacaoLocal', '')}</i>"
          ),
          tooltip=f"{oc['codigo']} - {oc['kmVia']}",
          icon=folium.Icon(
              color=cor_pino, icon="exclamation-triangle", prefix="fa"
          ),
      ).add_to(mapa)

  st_folium(
      mapa,
      use_container_width=True,
      height=420,
      returned_objects=[],
      key="mapa_ronda_leaflet",
  )


    
   