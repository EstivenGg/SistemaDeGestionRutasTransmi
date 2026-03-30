"""
tests/pruebas.py
----------------
Suite de pruebas del Sistema Inteligente de Rutas – TransMilenio.

Qué se prueba
-------------
  Categoría A – Base de conocimiento : integridad de estaciones y grafo
  Categoría B – Algoritmo A*         : correctitud de rutas calculadas
  Categoría C – Casos extremos       : entradas inválidas, misma estación
  Categoría D – Propiedades de IA    : admisibilidad de la heurística,
                                       simetría del grafo, alcanzabilidad

Salida
------
  tests/resultados/resultados_AAAAMMDD_HHMMSS.csv  – datos tabulares
  tests/resultados/reporte_AAAAMMDD_HHMMSS.txt     – reporte legible

Uso
---
  python tests/pruebas.py
"""

import csv
import math
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, List, Optional

# Permitir importar los módulos del proyecto desde la carpeta raíz
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from knowledge_base import BaseDeConocimiento
from pathfinder import SistemaRutas


# ═══════════════════════════════════════════════════════════════
#  MODELOS DE PRUEBA
# ═══════════════════════════════════════════════════════════════

@dataclass
class CasoPrueba:
    """Define un caso de prueba con su función evaluadora y valor esperado."""
    identificador : str
    descripcion   : str
    categoria     : str
    funcion       : Callable[[], Any]
    valor_esperado: Any


@dataclass
class ResultadoPrueba:
    """Almacena el resultado de ejecutar un CasoPrueba."""
    caso           : CasoPrueba
    valor_obtenido : Any
    paso           : bool
    error          : Optional[str]
    duracion_ms    : float

    @property
    def estado(self) -> str:
        return "PASÓ" if self.paso else "FALLÓ"


# ═══════════════════════════════════════════════════════════════
#  DEFINICIÓN DE CASOS DE PRUEBA
# ═══════════════════════════════════════════════════════════════

def construir_casos(base: BaseDeConocimiento, sistema: SistemaRutas) -> List[CasoPrueba]:
    """
    Retorna la lista completa de casos de prueba.
    Cada caso encapsula: qué se ejecuta y cuál es el resultado correcto.
    """

    # ── Helpers para extraer campos de la ruta ─────────────────────────
    def campos_ruta(origen: str, destino: str):
        """Ejecuta A* y retorna (minutos, transbordos, num_estaciones)."""
        resultado = sistema.buscar_ruta(origen, destino)
        if resultado is None:
            return None
        return (resultado["minutos"], resultado["transbordos"], len(resultado["ruta"]))

    def primera_y_ultima_estacion(origen: str, destino: str):
        """Verifica que la ruta empieza en origen y termina en destino."""
        resultado = sistema.buscar_ruta(origen, destino)
        if resultado is None:
            return None
        ruta = resultado["ruta"]
        return (ruta[0], ruta[-1])

    def ruta_es_nula(origen: str, destino: str) -> bool:
        """Retorna True si buscar_ruta devuelve None."""
        return sistema.buscar_ruta(origen, destino) is None

    def contar_estaciones() -> int:
        """Cuenta cuántos hechos (estaciones) hay en la base de conocimiento."""
        return len(base.estaciones)

    def grafo_es_bidireccional() -> bool:
        """
        Verifica la simetría del grafo: si A conecta con B al costo X,
        entonces B debe conectar con A al mismo costo X.
        """
        for nombre_estacion, vecinos in base.grafo.items():
            for nombre_vecino, costo_ida in vecinos:
                costos_vuelta = [
                    costo for destino, costo in base.grafo[nombre_vecino]
                    if destino == nombre_estacion
                ]
                if not costos_vuelta or costos_vuelta[0] != costo_ida:
                    return False
        return True

    def todas_las_estaciones_son_alcanzables() -> bool:
        """
        Ejecuta A* desde Portal Norte hacia cada estación de la red.
        Si alguna devuelve None, el grafo está desconectado.
        """
        estacion_base = "Portal Norte"
        for nombre_destino in base.listar_nombres():
            if nombre_destino == estacion_base:
                continue
            if sistema.buscar_ruta(estacion_base, nombre_destino) is None:
                return False
        return True

    def heuristica_nunca_sobreestima() -> bool:
        """
        Propiedad de ADMISIBILIDAD: h(n, destino) ≤ costo_real_restante.
        Verificamos que la heurística desde cada estación hasta Portal Sur
        no supere el tiempo real que devuelve A* para esa misma ruta.
        """
        estacion_destino = "Portal Sur"
        for nombre_nodo in base.listar_nombres():
            if nombre_nodo == estacion_destino:
                continue
            estimacion     = sistema._calcular_heuristica(nombre_nodo, estacion_destino)
            resultado_real = sistema.buscar_ruta(nombre_nodo, estacion_destino)
            if resultado_real is None:
                continue
            costo_real = resultado_real["minutos"]
            if estimacion > costo_real + 0.01:  # tolerancia numérica de 0.01 ms
                return False
        return True

    def ruta_inversa_tiene_mismo_tiempo(origen: str, destino: str) -> bool:
        """
        El grafo es no dirigido, por lo tanto:
        tiempo(A → B) == tiempo(B → A).
        """
        resultado_ida    = sistema.buscar_ruta(origen, destino)
        resultado_vuelta = sistema.buscar_ruta(destino, origen)
        if resultado_ida is None or resultado_vuelta is None:
            return False
        return resultado_ida["minutos"] == resultado_vuelta["minutos"]

    def heuristica_es_cero_para_misma_estacion() -> bool:
        """h(n, n) debe ser 0 para cualquier estación."""
        return all(
            sistema._calcular_heuristica(nombre, nombre) == 0.0
            for nombre in base.listar_nombres()
        )

    # ── Lista de casos ──────────────────────────────────────────────────
    return [

        # ── Categoría A: Base de conocimiento ──────────────────────────
        CasoPrueba(
            identificador  = "A-001",
            descripcion    = "La base de conocimiento debe tener exactamente 25 estaciones",
            categoria      = "Base de Conocimiento",
            funcion        = contar_estaciones,
            valor_esperado = 25,
        ),
        CasoPrueba(
            identificador  = "A-002",
            descripcion    = "El grafo debe ser bidireccional (misma arista en ambas direcciones)",
            categoria      = "Base de Conocimiento",
            funcion        = grafo_es_bidireccional,
            valor_esperado = True,
        ),
        CasoPrueba(
            identificador  = "A-003",
            descripcion    = "La penalización por transbordo debe ser 5.0 minutos",
            categoria      = "Base de Conocimiento",
            funcion        = lambda: base.PENALIZACION_TRANSBORDO,
            valor_esperado = 5.0,
        ),
        CasoPrueba(
            identificador  = "A-004",
            descripcion    = "Portal Norte debe existir en la base de conocimiento",
            categoria      = "Base de Conocimiento",
            funcion        = lambda: base.existe("Portal Norte"),
            valor_esperado = True,
        ),
        CasoPrueba(
            identificador  = "A-005",
            descripcion    = "Una estación inventada no debe existir en la base",
            categoria      = "Base de Conocimiento",
            funcion        = lambda: base.existe("Estación Fantasma"),
            valor_esperado = False,
        ),

        # ── Categoría B: Algoritmo A* ───────────────────────────────────
        CasoPrueba(
            identificador  = "B-001",
            descripcion    = "Misma estación → 0 min, 0 transbordos, 1 estación en la ruta",
            categoria      = "Algoritmo A*",
            funcion        = lambda: campos_ruta("Portal Norte", "Portal Norte"),
            valor_esperado = (0.0, 0, 1),
        ),
        CasoPrueba(
            identificador  = "B-002",
            descripcion    = "Ruta solo por Caracas (Portal Norte → Portal Sur): 56.5 min, 0 transbordos, 18 estaciones",
            categoria      = "Algoritmo A*",
            funcion        = lambda: campos_ruta("Portal Norte", "Portal Sur"),
            valor_esperado = (56.5, 0, 18),
        ),
        CasoPrueba(
            identificador  = "B-003",
            descripcion    = "Ruta con 1 transbordo Caracas→Calle80 (Portal Norte → Portal 80): 58.5 min",
            categoria      = "Algoritmo A*",
            funcion        = lambda: campos_ruta("Portal Norte", "Portal 80"),
            valor_esperado = (58.5, 1, 16),
        ),
        CasoPrueba(
            identificador  = "B-004",
            descripcion    = "Ruta con 2 transbordos (Portal 80 → Portal Américas): 52.0 min",
            categoria      = "Algoritmo A*",
            funcion        = lambda: campos_ruta("Portal 80", "Portal Américas"),
            valor_esperado = (52.0, 2, 9),
        ),
        CasoPrueba(
            identificador  = "B-005",
            descripcion    = "Ruta corta misma troncal Calle80 (Portal 80 → Av. Rojas): 10.0 min",
            categoria      = "Algoritmo A*",
            funcion        = lambda: campos_ruta("Portal 80", "Av. Rojas"),
            valor_esperado = (10.0, 0, 3),
        ),
        CasoPrueba(
            identificador  = "B-006",
            descripcion    = "Ruta con 2 transbordos vía NQS (Portal Norte → Portal El Dorado): 56.5 min",
            categoria      = "Algoritmo A*",
            funcion        = lambda: campos_ruta("Portal Norte", "Portal El Dorado"),
            valor_esperado = (56.5, 2, 15),
        ),
        CasoPrueba(
            identificador  = "B-007",
            descripcion    = "La ruta debe iniciar en el origen y terminar en el destino",
            categoria      = "Algoritmo A*",
            funcion        = lambda: primera_y_ultima_estacion("Portal Norte", "Portal 80"),
            valor_esperado = ("Portal Norte", "Portal 80"),
        ),

        # ── Categoría C: Casos extremos ─────────────────────────────────
        CasoPrueba(
            identificador  = "C-001",
            descripcion    = "Estación de origen inexistente → debe retornar None",
            categoria      = "Casos Extremos",
            funcion        = lambda: ruta_es_nula("Estación XYZ", "Portal Sur"),
            valor_esperado = True,
        ),
        CasoPrueba(
            identificador  = "C-002",
            descripcion    = "Estación de destino inexistente → debe retornar None",
            categoria      = "Casos Extremos",
            funcion        = lambda: ruta_es_nula("Portal Norte", "Estación ABC"),
            valor_esperado = True,
        ),
        CasoPrueba(
            identificador  = "C-003",
            descripcion    = "Ambas estaciones inexistentes → debe retornar None",
            categoria      = "Casos Extremos",
            funcion        = lambda: ruta_es_nula("X", "Y"),
            valor_esperado = True,
        ),
        CasoPrueba(
            identificador  = "C-004",
            descripcion    = "Cadena vacía como origen → debe retornar None",
            categoria      = "Casos Extremos",
            funcion        = lambda: ruta_es_nula("", "Portal Norte"),
            valor_esperado = True,
        ),

        # ── Categoría D: Propiedades de IA ──────────────────────────────
        CasoPrueba(
            identificador  = "D-001",
            descripcion    = "Todas las estaciones son alcanzables desde Portal Norte",
            categoria      = "Propiedades de IA",
            funcion        = todas_las_estaciones_son_alcanzables,
            valor_esperado = True,
        ),
        CasoPrueba(
            identificador  = "D-002",
            descripcion    = "Heurística admisible: h(n) ≤ costo_real para todo n hacia Portal Sur",
            categoria      = "Propiedades de IA",
            funcion        = heuristica_nunca_sobreestima,
            valor_esperado = True,
        ),
        CasoPrueba(
            identificador  = "D-003",
            descripcion    = "Heurística h(n, n) = 0 para cualquier estación consigo misma",
            categoria      = "Propiedades de IA",
            funcion        = heuristica_es_cero_para_misma_estacion,
            valor_esperado = True,
        ),
        CasoPrueba(
            identificador  = "D-004",
            descripcion    = "Grafo simétrico: tiempo(Portal Norte→Sur) == tiempo(Portal Sur→Norte)",
            categoria      = "Propiedades de IA",
            funcion        = lambda: ruta_inversa_tiene_mismo_tiempo("Portal Norte", "Portal Sur"),
            valor_esperado = True,
        ),
        CasoPrueba(
            identificador  = "D-005",
            descripcion    = "Grafo simétrico: tiempo(Portal Norte→Portal 80) == tiempo(Portal 80→Portal Norte)",
            categoria      = "Propiedades de IA",
            funcion        = lambda: ruta_inversa_tiene_mismo_tiempo("Portal Norte", "Portal 80"),
            valor_esperado = True,
        ),
    ]


# ═══════════════════════════════════════════════════════════════
#  EJECUTOR DE PRUEBAS
# ═══════════════════════════════════════════════════════════════

class EjecutorPruebas:
    """
    Ejecuta todos los casos de prueba y guarda los resultados
    en archivos CSV y TXT con marca de tiempo en el nombre.
    """

    CARPETA_RESULTADOS = os.path.join(os.path.dirname(__file__), "resultados")

    def __init__(self, casos: List[CasoPrueba]):
        self.casos      = casos
        self.resultados : List[ResultadoPrueba] = []
        os.makedirs(self.CARPETA_RESULTADOS, exist_ok=True)

    # ------------------------------------------------------------------
    # Ejecución
    # ------------------------------------------------------------------
    def ejecutar_todos(self) -> None:
        """Corre cada caso de prueba y almacena su resultado."""
        print("\n" + "=" * 60)
        print("  EJECUTANDO SUITE DE PRUEBAS – TRANSMILENIO")
        print("=" * 60)

        for caso in self.casos:
            inicio     = time.perf_counter()
            try:
                valor_obtenido = caso.funcion()
                paso           = (valor_obtenido == caso.valor_esperado)
                error          = None
            except Exception as excepcion:
                valor_obtenido = None
                paso           = False
                error          = str(excepcion)

            duracion_ms = round((time.perf_counter() - inicio) * 1000, 2)
            resultado   = ResultadoPrueba(
                caso           = caso,
                valor_obtenido = valor_obtenido,
                paso           = paso,
                error          = error,
                duracion_ms    = duracion_ms,
            )
            self.resultados.append(resultado)

            icono = "✓" if paso else "✗"
            print(f"  [{icono}] {caso.identificador}  {caso.descripcion[:55]}")

        total_pruebas = len(self.resultados)
        total_pasaron = sum(1 for resultado in self.resultados if resultado.paso)
        print("─" * 60)
        print(f"  Resultado: {total_pasaron}/{total_pruebas} pruebas pasaron")
        print("=" * 60)

    # ------------------------------------------------------------------
    # Guardado de resultados
    # ------------------------------------------------------------------
    def guardar_resultados(self) -> None:
        """Genera los archivos CSV y TXT con todos los resultados."""
        marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
        ruta_csv = os.path.join(self.CARPETA_RESULTADOS, f"resultados_{marca_tiempo}.csv")
        ruta_txt = os.path.join(self.CARPETA_RESULTADOS, f"reporte_{marca_tiempo}.txt")

        self._guardar_csv(ruta_csv)
        self._guardar_txt(ruta_txt)

        print(f"\n  Archivos guardados:")
        print(f"    CSV → {ruta_csv}")
        print(f"    TXT → {ruta_txt}\n")

    def _guardar_csv(self, ruta_archivo: str) -> None:
        """
        Escribe los resultados en formato CSV con las columnas:
        id, categoria, descripcion, estado, esperado, obtenido,
        duracion_ms, error
        """
        columnas = [
            "id",
            "categoria",
            "descripcion",
            "estado",
            "valor_esperado",
            "valor_obtenido",
            "duracion_ms",
            "error",
        ]
        with open(ruta_archivo, "w", newline="", encoding="utf-8") as archivo_csv:
            escritor = csv.DictWriter(archivo_csv, fieldnames=columnas)
            escritor.writeheader()
            for resultado in self.resultados:
                escritor.writerow({
                    "id"             : resultado.caso.identificador,
                    "categoria"      : resultado.caso.categoria,
                    "descripcion"    : resultado.caso.descripcion,
                    "estado"         : resultado.estado,
                    "valor_esperado" : resultado.caso.valor_esperado,
                    "valor_obtenido" : resultado.valor_obtenido,
                    "duracion_ms"    : resultado.duracion_ms,
                    "error"          : resultado.error or "",
                })

    def _guardar_txt(self, ruta_archivo: str) -> None:
        """
        Escribe un reporte legible con resumen global y detalle
        por categoría, incluyendo los casos que fallaron.
        """
        total_pruebas = len(self.resultados)
        total_pasaron = sum(1 for resultado in self.resultados if resultado.paso)
        total_fallaron = total_pruebas - total_pasaron
        tiempo_total_ms = sum(resultado.duracion_ms for resultado in self.resultados)

        categorias = sorted({resultado.caso.categoria for resultado in self.resultados})

        with open(ruta_archivo, "w", encoding="utf-8") as archivo_txt:
            sep = "=" * 60
            sep_fino = "-" * 60

            # Encabezado
            archivo_txt.write(f"{sep}\n")
            archivo_txt.write("  REPORTE DE PRUEBAS – SISTEMA DE RUTAS TRANSMILENIO\n")
            archivo_txt.write(f"{sep}\n")
            archivo_txt.write(f"  Fecha y hora : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            archivo_txt.write(f"  Total pruebas: {total_pruebas}\n")
            archivo_txt.write(f"  Pasaron      : {total_pasaron}\n")
            archivo_txt.write(f"  Fallaron     : {total_fallaron}\n")
            archivo_txt.write(f"  Tiempo total : {tiempo_total_ms:.1f} ms\n")
            archivo_txt.write(f"{sep}\n\n")

            # Detalle por categoría
            for nombre_categoria in categorias:
                resultados_categoria = [
                    resultado for resultado in self.resultados
                    if resultado.caso.categoria == nombre_categoria
                ]
                pasaron_cat = sum(1 for resultado in resultados_categoria if resultado.paso)

                archivo_txt.write(f"  CATEGORÍA: {nombre_categoria}  ({pasaron_cat}/{len(resultados_categoria)})\n")
                archivo_txt.write(f"  {sep_fino}\n")

                for resultado in resultados_categoria:
                    icono = "✓" if resultado.paso else "✗"
                    archivo_txt.write(f"  [{icono}] {resultado.caso.identificador}\n")
                    archivo_txt.write(f"       Prueba   : {resultado.caso.descripcion}\n")
                    archivo_txt.write(f"       Esperado : {resultado.caso.valor_esperado}\n")
                    archivo_txt.write(f"       Obtenido : {resultado.valor_obtenido}\n")
                    archivo_txt.write(f"       Duración : {resultado.duracion_ms} ms\n")
                    if resultado.error:
                        archivo_txt.write(f"       Error    : {resultado.error}\n")
                    archivo_txt.write("\n")

            # Resumen final
            archivo_txt.write(f"{sep}\n")
            if total_fallaron == 0:
                archivo_txt.write("  TODAS LAS PRUEBAS PASARON CORRECTAMENTE.\n")
            else:
                archivo_txt.write(f"  ATENCIÓN: {total_fallaron} prueba(s) fallaron.\n")
                archivo_txt.write("  Casos fallidos:\n")
                for resultado in self.resultados:
                    if not resultado.paso:
                        archivo_txt.write(f"    - {resultado.caso.identificador}: {resultado.caso.descripcion}\n")
            archivo_txt.write(f"{sep}\n")


# ═══════════════════════════════════════════════════════════════
#  PUNTO DE ENTRADA
# ═══════════════════════════════════════════════════════════════

def main():
    base    = BaseDeConocimiento()
    sistema = SistemaRutas(base)

    casos    = construir_casos(base, sistema)
    ejecutor = EjecutorPruebas(casos)

    ejecutor.ejecutar_todos()
    ejecutor.guardar_resultados()


if __name__ == "__main__":
    main()
