import math


def formatar_km(km: float) -> str:
    return f"KM {km:.3f}".replace(".", ",")


def formatar_distancia(metros: float) -> str:
    if metros >= 1000:
        return f"{metros / 1000:.2f} km"
    return f"{round(metros)} m"


def formatar_tempo(segundos: int) -> str:
    h = segundos // 3600
    m = (segundos % 3600) // 60
    s = segundos % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def calcular_distancia(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    if None in (lat1, lon1, lat2, lon2):
        return 0.0
        R = 6371e3
        p1 = math.radians(lat1)
        p2 = math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        a = max(0.0, min(1.0, a))
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def obter_km_atual(
    km_inicial: float, dist_total_metros: float, sentido_via: int
) -> float:
    return km_inicial + ((dist_total_metros / 1000.0) * sentido_via)
