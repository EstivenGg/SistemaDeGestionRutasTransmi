

from typing import List, Optional

from knowledge_base import BaseDeConocimiento
from pathfinder import SistemaRutas

SEPARADOR = "─" * 60


# Funciones de presentación

def mostrar_banner():
    print("=" * 60)
    print("  SISTEMA INTELIGENTE DE RUTAS – TRANSMILENIO BOGOTÁ")
    print("  Motor: A* (A estrella)  |  Base de Conocimiento Lógica")
    print("=" * 60)


def mostrar_tabla_estaciones(base: BaseDeConocimiento) -> List[str]:
    """Imprime la tabla de estaciones y devuelve la lista ordenada."""
    nombres = base.listar_nombres()
    print(f"\n  {'#':>3}  {'Estación':<28}  Troncal")
    print(f"  {SEPARADOR}")
    for numero, nombre in enumerate(nombres, 1):
        estacion = base.estaciones[nombre]
        print(f"  {numero:>3}. {nombre:<28}  {estacion.troncal}")
    return nombres


def mostrar_resultado(resultado: dict, origen: str, destino: str):
    """Presenta la ruta calculada de forma clara y legible."""
    ruta = resultado["ruta"]
    print(f"\n  {SEPARADOR}")
    print(f"  RUTA ÓPTIMA:  {origen}  →  {destino}")
    print(f"  {SEPARADOR}")
    print(f"\n  Itinerario ({len(ruta)} estaciones):\n")
    for posicion, nombre_estacion in enumerate(ruta):
        if   posicion == 0:            marca = "  [INICIO] "
        elif posicion == len(ruta)-1:  marca = "  [DESTINO]"
        else:                          marca = "     ↓     "
        print(f"{marca}  {nombre_estacion}")
    print(f"\n  {SEPARADOR}")
    print(f"  Tiempo estimado : {resultado['minutos']} minutos")
    print(f"  Paradas         : {len(ruta) - 1}")
    print(f"  Transbordos     : {resultado['transbordos']}")
    print(f"  {SEPARADOR}\n")


# Entrada del usuario

def pedir_estacion(base: BaseDeConocimiento, etiqueta: str) -> Optional[str]:
    """
    Solicita una estación por número o por búsqueda parcial de nombre.
    Devuelve None si el usuario pulsa Enter sin escribir nada (cancelar).
    """
    nombres = mostrar_tabla_estaciones(base)
    while True:
        entrada = input(f"\n  {etiqueta} (número o nombre, Enter=cancelar): ").strip()
        if not entrada:
            return None
        if entrada.isdigit():
            indice = int(entrada) - 1
            if 0 <= indice < len(nombres):
                print(f"  → Seleccionada: {nombres[indice]}")
                return nombres[indice]
            print("  [!] Número fuera de rango.")
        else:
            coincidencias = [nombre for nombre in nombres if entrada.lower() in nombre.lower()]
            if len(coincidencias) == 1:
                print(f"  → Seleccionada: {coincidencias[0]}")
                return coincidencias[0]
            if len(coincidencias) > 1:
                print(f"  [!] Coincidencias múltiples: {', '.join(coincidencias)}")
            else:
                print("  [!] Sin coincidencias. Intente de nuevo.")


# Bucle principal del menú

def ejecutar_menu(base: BaseDeConocimiento, sistema: SistemaRutas):
    """Bucle interactivo principal. Recibe las dependencias inyectadas."""
    mostrar_banner()

    while True:
        print(f"\n  {SEPARADOR}")
        print("  MENÚ PRINCIPAL")
        print(f"  {SEPARADOR}")
        print("  1. Buscar ruta entre estaciones")
        print("  2. Ver todas las estaciones disponibles")
        print("  3. Salir")
        print(f"  {SEPARADOR}")
        opcion = input("  Opción: ").strip()

        if opcion == "1":
            print(f"\n  -- BUSCAR RUTA {'─' * 42}")
            origen  = pedir_estacion(base, "Estación de ORIGEN ")
            if origen is None:
                print("  Operación cancelada.")
                continue
            destino = pedir_estacion(base, "Estación de DESTINO")
            if destino is None:
                print("  Operación cancelada.")
                continue

            print(f"\n  Calculando: {origen}  →  {destino} …")
            resultado = sistema.buscar_ruta(origen, destino)
            if resultado:
                mostrar_resultado(resultado, origen, destino)
            else:
                print("\n  [!] No existe ruta entre las estaciones indicadas.\n")
            input("  Presione Enter para continuar…")

        elif opcion == "2":
            mostrar_tabla_estaciones(base)
            input(f"\n  Presione Enter para continuar…")

        elif opcion == "3":
            print("\n  ¡Hasta pronto! Buen viaje en TransMilenio.\n")
            break

        else:
            print("  [!] Opción inválida. Elija 1, 2 o 3.")
