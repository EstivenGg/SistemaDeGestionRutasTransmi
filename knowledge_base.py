from typing import Dict, List, Tuple

from models import Estacion


class BaseDeConocimiento:

    # Regla global del dominio: cambiar de troncal tiene un costo fijo
    PENALIZACION_TRANSBORDO: float = 5.0  # minutos

    def __init__(self):
        self.estaciones: Dict[str, Estacion]               = {}
        self.grafo:      Dict[str, List[Tuple[str, float]]] = {}
        self._cargar_hechos()
        self._cargar_reglas()

    # HECHOS: 25 estaciones reales con coordenadas aproximadas
    def _cargar_hechos(self):
        """
        Población inicial de la base de conocimiento.
        Cada tupla codifica el hecho: estacion(nombre, troncal, latitud, longitud).
        """
        hechos: List[Tuple[str, str, float, float]] = [
            # -- Troncal Caracas --------------------------------------------------
            ("Portal Norte",       "Caracas",  4.7600, -74.0480),
            ("Calle 187",          "Caracas",  4.7420, -74.0480),
            ("Pepe Sierra",        "Caracas",  4.7280, -74.0480),
            ("Calle 146",          "Caracas",  4.7070, -74.0480),
            ("Toberin",            "Caracas",  4.6950, -74.0500),
            ("Mazuren",            "Caracas",  4.6850, -74.0520),
            ("Alcalá",             "Caracas",  4.7020, -74.0550),
            ("Calle 100",          "Caracas",  4.6860, -74.0550),
            ("Héroes",             "Caracas",  4.6720, -74.0580),
            ("Calle 72",           "Caracas",  4.6650, -74.0650),
            ("Calle 45",           "Caracas",  4.6430, -74.0650),
            ("Marly",              "Caracas",  4.6340, -74.0680),
            ("Calle 26",           "Caracas",  4.6180, -74.0700),
            ("Ricaurte",           "Caracas",  4.6100, -74.0780),
            ("General Santander",  "Caracas",  4.5920, -74.0820),
            ("Banderas",           "Caracas",  4.5800, -74.0920),
            ("Avenida 68",         "Caracas",  4.5680, -74.0920),
            ("Portal Sur",         "Caracas",  4.5480, -74.0940),
            # -- Troncal Calle 80 -------------------------------------------------
            ("Portal 80",          "Calle80",  4.6750, -74.1650),
            ("Granja-Carrera 77",  "Calle80",  4.6720, -74.1400),
            ("Av. Rojas",          "Calle80",  4.6520, -74.1150),
            # -- Troncal NQS ------------------------------------------------------
            ("Portal El Dorado",   "NQS",      4.6400, -74.1300),
            ("NQS-Calle 30 Sur",   "NQS",      4.5950, -74.1030),
            # -- Troncal Américas -------------------------------------------------
            ("Portal Américas",    "Americas", 4.5580, -74.1480),
            ("Mundo Aventura",     "Americas", 4.5660, -74.1220),
        ]

        for nombre, troncal, latitud, longitud in hechos:
            self.estaciones[nombre] = Estacion(nombre, troncal, latitud, longitud)
            self.grafo[nombre]      = []

    # REGLAS: conexiones bidireccionales (pesos en minutos)
    def _cargar_reglas(self):
        """
        Define las REGLAS de conectividad del grafo.
        Forma: conecta(estacion_a, estacion_b, tiempo_minutos)
        Significa: "se puede viajar entre ambas estaciones en N minutos".
        """
        aristas: List[Tuple[str, str, float]] = [
            # -- Troncal Caracas (Norte -> Sur) -----------------------------------
            ("Portal Norte",       "Calle 187",          3.0),
            ("Calle 187",          "Pepe Sierra",         3.0),
            ("Pepe Sierra",        "Calle 146",           3.0),
            ("Calle 146",          "Toberin",             2.5),
            ("Toberin",            "Mazuren",             2.5),
            ("Mazuren",            "Alcalá",              3.0),
            ("Alcalá",             "Calle 100",           3.0),
            ("Calle 100",          "Héroes",              2.5),
            ("Héroes",             "Calle 72",            3.0),
            ("Calle 72",           "Calle 45",            3.0),
            ("Calle 45",           "Marly",               3.0),
            ("Marly",              "Calle 26",            4.0),
            ("Calle 26",           "Ricaurte",            5.0),
            ("Ricaurte",           "General Santander",   4.0),
            ("General Santander",  "Banderas",            4.0),
            ("Banderas",           "Avenida 68",          3.0),
            ("Avenida 68",         "Portal Sur",          5.0),
            # -- Troncal Calle 80 -------------------------------------------------
            ("Portal 80",          "Granja-Carrera 77",   5.0),
            ("Granja-Carrera 77",  "Av. Rojas",           5.0),
            # -- Troncal NQS ------------------------------------------------------
            ("Portal El Dorado",   "NQS-Calle 30 Sur",    8.0),
            # -- Troncal Américas -------------------------------------------------
            ("Portal Américas",    "Mundo Aventura",       6.0),
            # -- Conexiones inter-troncales (nodos de transbordo) -----------------
            ("Av. Rojas",          "Portal El Dorado",     3.0),  # Calle80 <-> NQS
            ("Av. Rojas",          "Calle 26",             8.0),  # Calle80 <-> Caracas
            ("NQS-Calle 30 Sur",   "Ricaurte",             4.0),  # NQS <-> Caracas
            ("Mundo Aventura",     "Banderas",             5.0),  # Americas <-> Caracas
        ]

        for estacion_a, estacion_b, tiempo_minutos in aristas:
            self._agregar_arista(estacion_a, estacion_b, tiempo_minutos)

    def _agregar_arista(self, estacion_a: str, estacion_b: str, tiempo_minutos: float):
        """Registra una conexión bidireccional entre dos estaciones."""
        if estacion_a not in self.grafo or estacion_b not in self.grafo:
            print(f"[ADVERTENCIA] Estación desconocida: {estacion_a!r} o {estacion_b!r}")
            return
        self.grafo[estacion_a].append((estacion_b, tiempo_minutos))
        self.grafo[estacion_b].append((estacion_a, tiempo_minutos))

    # Consultas
    def listar_nombres(self) -> List[str]:
        """Devuelve los nombres de todas las estaciones en orden alfabético."""
        return sorted(self.estaciones.keys())

    def existe(self, nombre: str) -> bool:
        return nombre in self.estaciones
