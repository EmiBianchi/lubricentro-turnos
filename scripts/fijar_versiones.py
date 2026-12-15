"""Fija en cada requirements.txt la versión exacta instalada en el entorno virtual.

Con "Flask~=3.1" dos instalaciones hechas en días distintos pueden quedar con
versiones distintas; con "Flask==3.1.2" la imagen de Docker y la computadora de
cada desarrollador instalan exactamente lo mismo que se probó.

Uso, con el entorno virtual activado y las librerías ya instaladas:
    python scripts/fijar_versiones.py

Solo usa la biblioteca estándar. Si falta instalar alguna librería no modifica
ningún archivo y avisa cuál es.
"""
import re
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# Línea de requirements con nombre y versión: "Flask~=3.1", "requests==2.32.3"...
DEPENDENCIA = re.compile(r"^(?P<nombre>[A-Za-z0-9._-]+)\s*(~=|==|>=)")


def versiones_fijadas(archivo: Path) -> tuple[list[str], list[str]]:
    """Calcula el nuevo contenido del archivo sin escribirlo.

    :return: (líneas con "nombre==versión instalada", librerías que no están instaladas).
    """
    lineas, faltantes = [], []
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        coincidencia = DEPENDENCIA.match(linea)
        if coincidencia:
            nombre = coincidencia["nombre"]
            try:
                linea = f"{nombre}=={version(nombre)}"
            except PackageNotFoundError:
                faltantes.append(nombre)
        lineas.append(linea)
    return lineas, faltantes


def main() -> None:
    archivos = sorted(RAIZ.glob("ms-*/requirements.txt"))
    resultados = {archivo: versiones_fijadas(archivo) for archivo in archivos}
    faltantes = sorted({nombre for _, falta in resultados.values() for nombre in falta})
    if faltantes:
        print("[ERROR] No están instaladas: " + ", ".join(faltantes))
        print("        Instalarlas con: pip install -r ms-usuarios\\requirements.txt "
              "-r ms-vehiculos\\requirements.txt -r ms-turnos\\requirements.txt")
        sys.exit(1)
    for archivo, (lineas, _) in resultados.items():
        archivo.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        print(f"[OK] {archivo.relative_to(RAIZ)}")
        for linea in lineas:
            print(f"     {linea}")


if __name__ == "__main__":
    main()
