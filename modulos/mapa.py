import json
import streamlit.components.v1 as components


def exibir_mapa_leaflet(
    pos_atual: tuple, trilha: list, ocorrencias: list, nome_usuario: str
):
    lat, lon = pos_atual
    trilha_json = json.dumps(trilha)
    ocorrencias_json = json.dumps(ocorrencias)

    html_mapa = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <link rel="stylesheet" href="https://unpkg.com" />
      <script src="https://unpkg.com"></script>
      <style>
        body {{ margin: 0; padding: 0; font-family: sans-serif; }}
        #map {{ width: 100%; height: 380px; border-radius: 8px; border: 1px solid #ddd; }}
        #alertaRadar {{
          display: none; position: absolute; top: 10px; left: 50px; right: 10px;
          z-index: 1000; background: #dc3545; color: white; padding: 10px 14px;
          border-radius: 6px; font-weight: bold; font-size: 13px;
          box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        }}
        .btn-som {{
          position: absolute; bottom: 15px; left: 10px; z-index: 1000;
          background: white; border: 1px solid #ccc; padding: 6px 10px;
          border-radius: 5px; cursor: pointer; font-size: 13px; font-weight: bold;
          box-shadow: 0 1px 4px rgba(0,0,0,0.2);
        }}
      </style>
    </head>
    <body>
      <div id="alertaRadar"></div>
      <button class="btn-som" onclick="ativarSomRadar()" id="btnSom">🔇 Ativar Som Radar</button>
      <div id="map"></div>

      <script>
        const posAtual = [{lat}, {lon}];
        const trilha = {trilha_json};
        const ocorrencias = {ocorrencias_json};
        let somAtivo = false;
        let ultimoAlertaId = null;

        const map = L.map('map').setView(posAtual, 16);
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
          maxZoom: 19,
          attribution: '© OpenStreetMap'
        }}).addTo(map);

        if (trilha.length > 1) {{
          L.polyline(trilha, {{ color: '#0d6efd', weight: 5 }}).addTo(map);
        }}

        L.circleMarker(posAtual, {{
          radius: 8, fillColor: "#0d6efd", color: "#fff", weight: 2, opacity: 1, fillOpacity: 0.9
        }}).addTo(map).bindPopup("<b>Operador:</b> {nome_usuario}");

        function ativarSomRadar() {{
          somAtivo = !somAtivo;
          document.getElementById("btnSom").innerText = somAtivo ? "🔊 Radar Ativo" : "🔇 Ativar Som Radar";
          if (somAtivo && 'speechSynthesis' in window) {{
            const msg = new SpeechSynthesisUtterance("Radar sonoro ativado.");
            msg.lang = "pt-BR";
            window.speechSynthesis.speak(msg);
          }}
        }}

        function calcDist(lat1, lon1, lat2, lon2) {{
          const R = 6371e3;
          const p1 = lat1 * Math.PI / 180, p2 = lat2 * Math.PI / 180;
          const dp = (lat2 - lat1) * Math.PI / 180, dl = (lon2 - lon1) * Math.PI / 180;
          const a = Math.sin(dp/2)**2 + Math.cos(p1)*Math.cos(p2)*Math.sin(dl/2)**2;
          return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        }}

        ocorrencias.forEach(oc => {{
          if (!oc.lat || !oc.lon) return;
          const corrigido = oc.status === "CORRIGIDO";
          const cor = corrigido ? "#198754" : "#dc3545";

          const marker = L.circleMarker([oc.lat, oc.lon], {{
            radius: 9, fillColor: cor, color: "#fff", weight: 2, fillOpacity: 0.9
          }}).addTo(map);

          marker.bindPopup(`
            <b>${{oc.codigo}} (${{oc.kmVia || ''}})</b><br>
            Status: <b>${{oc.status}}</b><br>
            ${{oc.descricaoAcao}}
          `);

          if (!corrigido) {{
            const dist = calcDist(posAtual[0], posAtual[1], oc.lat, oc.lon);
            if (dist <= 50) {{
              const box = document.getElementById("alertaRadar");
              box.style.display = "block";
              box.innerText = `⚠️ ALERTA (${{Math.round(dist)}}m): ${{oc.codigo}} - ${{oc.descricaoAcao}}`;
              if (somAtivo && ultimoAlertaId !== oc.id && 'speechSynthesis' in window) {{
                ultimoAlertaId = oc.id;
                const fala = new SpeechSynthesisUtterance(`Atenção, ocorrência ${{oc.codigo}} a ${{Math.round(dist)}} metros.`);
                fala.lang = "pt-BR";
                window.speechSynthesis.speak(fala);
              }}
            }}
          }}
        }});
      </script>
    </body>
    </html>
    """
    components.html(html_mapa, height=390)
