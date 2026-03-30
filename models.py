
class Estacion:

    def __init__(self, nombre: str, troncal: str, latitud: float, longitud: float):
        self.nombre   = nombre
        self.troncal  = troncal
        self.latitud  = latitud
        self.longitud = longitud

    def __repr__(self) -> str:
        return f"Estacion({self.nombre!r}, troncal={self.troncal!r})"
