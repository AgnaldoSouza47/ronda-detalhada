import pandas as pd


def gerar_csv_ocorrencias(ocorrencias: list) -> bytes:
    linhas = []
    for i in ocorrencias:
        lat, lon = i.get("lat", 0.0), i.get("lon", 0.0)
        linhas.append({
            "Codigo": i.get("codigo", ""),
            "KM Via": i.get("kmVia", ""),
            "Atuacao": i.get("descricaoAcao", ""),
            "Referencia": i.get("observacaoLocal", ""),
            "Status": i.get("status", ""),
            "Lat": f"{lat:.6f}",
            "Lon": f"{lon:.6f}",
            "Distancia": i.get("distanciaNoMomento", ""),
            "Data Reg": i.get("dataRegistro", ""),
            "Registrado Por": i.get("registradoPor", ""),
            "Data Corr": i.get("corrigidoEm") or "",
            "Corrigido Por": i.get("corrigidoPor") or "",
            "Maps": f"https://google.com{lat},{lon}"
        })
    return pd.DataFrame(linhas).to_csv(sep=";", index=False).encode("utf-8-sig")
