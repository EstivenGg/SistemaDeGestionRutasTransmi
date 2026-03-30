import heapq
import math
from typing import Dict, List, Optional, Tuple

from knowledge_base import BaseDeConocimiento


class SistemaRutas:
    """
    Motor de inferencia basado en A*.

    Proceso de inferencia
    ---------------------
    1. Se parte del nodo origen con costo_acumulado = 0.
    2. En cada iteración se expande el nodo con menor costo_estimado.
    3. Al moverse a una estación de otra troncal se aplica
       PENALIZACION_TRANSBORDO al costo acumulado y se registra el transbordo.
    4. Al alcanzar el destino se retorna la ruta óptima.
    """

    VELOCIDAD_KMH: float = 55.0  # velocidad de referencia para la heurística

    def __init__(self, base: BaseDeConocimiento):
        self.base = base

    # HEURÍSTICA: distancia Haversine convertida a minutos
    def _calcular_heuristica(self, nombre_nodo: str, nombre_destino: str) -> float:
        """
        Estima el tiempo mínimo restante entre nombre_nodo y nombre_destino.
        """
        estacion_nodo    = self.base.estaciones[nombre_nodo]
        estacion_destino = self.base.estaciones[nombre_destino]

        radio_tierra_km   = 6_371.0
        lat_rad_nodo      = math.radians(estacion_nodo.latitud)
        lon_rad_nodo      = math.radians(estacion_nodo.longitud)
        lat_rad_destino   = math.radians(estacion_destino.latitud)
        lon_rad_destino   = math.radians(estacion_destino.longitud)

        diferencia_lat    = lat_rad_destino - lat_rad_nodo
        diferencia_lon    = lon_rad_destino - lon_rad_nodo

        termino_haversine = (
            math.sin(diferencia_lat / 2) ** 2
            + math.cos(lat_rad_nodo)
            * math.cos(lat_rad_destino)
            * math.sin(diferencia_lon / 2) ** 2
        )
        distancia_km = 2 * radio_tierra_km * math.asin(math.sqrt(termino_haversine))

        return (distancia_km / self.VELOCIDAD_KMH) * 60.0  # → minutos

    # INFERENCIA: búsqueda A*
    def buscar_ruta(self, origen: str, destino: str) -> Optional[dict]:
        """
        Ejecuta A* desde `origen` hasta `destino`.

        Cada entrada de la frontera (min-heap ordenado por costo_estimado):
            (costo_estimado, costo_acumulado, nodo, ruta, troncal_actual, transbordos)
        """
        if not self.base.existe(origen) or not self.base.existe(destino):
            return None

        if origen == destino:
            return {"ruta": [origen], "minutos": 0.0, "transbordos": 0}

        troncal_inicio = self.base.estaciones[origen].troncal

        # Frontera: cola de prioridad ordenada por costo_estimado
        frontera: List[Tuple] = [
            (0.0, 0.0, origen, [origen], troncal_inicio, 0)
        ]

        # costo_minimo_por_nodo[nodo] = menor costo_acumulado conocido
        # Equivale al conjunto CERRADO de la búsqueda clásica
        costo_minimo_por_nodo: Dict[str, float] = {}

        while frontera:
            (costo_estimado,
             costo_acumulado,
             nodo,
             ruta,
             troncal_previa,
             transbordos) = heapq.heappop(frontera)

            # Poda: descartamos si ya procesamos este nodo con menor costo
            if nodo in costo_minimo_por_nodo and costo_minimo_por_nodo[nodo] <= costo_acumulado:
                continue
            costo_minimo_por_nodo[nodo] = costo_acumulado

            # Condición de meta
            if nodo == destino:
                return {
                    "ruta":        ruta,
                    "minutos":     round(costo_acumulado, 1),
                    "transbordos": transbordos,
                }

            # Expansión de sucesores
            for vecino, tiempo_viaje in self.base.grafo.get(nodo, []):
                troncal_vecino = self.base.estaciones[vecino].troncal

                # Regla de inferencia: cambio de troncal → penalización
                penalizacion       = 0.0
                nuevos_transbordos = transbordos
                if troncal_vecino != troncal_previa:
                    penalizacion       = self.base.PENALIZACION_TRANSBORDO
                    nuevos_transbordos += 1

                nuevo_costo_acumulado = costo_acumulado + tiempo_viaje + penalizacion
                nuevo_costo_estimado  = nuevo_costo_acumulado + self._calcular_heuristica(vecino, destino)

                if nuevo_costo_acumulado < costo_minimo_por_nodo.get(vecino, math.inf):
                    heapq.heappush(frontera, (
                        nuevo_costo_estimado,
                        nuevo_costo_acumulado,
                        vecino,
                        ruta + [vecino],
                        troncal_vecino,
                        nuevos_transbordos,
                    ))

        return None  # No existe ruta en la base de conocimiento
