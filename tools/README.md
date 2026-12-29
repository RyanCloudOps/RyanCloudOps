# Herramientas del perfil

| Archivo | Para qué sirve |
| --- | --- |
| `build.py` | Genera los SVG animados de `assets/` |
| `update_streak.py` | Lee las contribuciones y regenera solo el panel `streak`; lo ejecuta la Action diaria |
| `check.py` | Comprueba que los SVG enlazados existen y son XML válido |
| `data.json` | Datos de GitHub que usa el generador |

## Uso

```sh
pip install -r tools/requirements.txt

# vista previa en otra carpeta, sin tocar assets/
python tools/build.py negro preview

# regenerar assets/ con el color del perfil
python tools/build.py

# comprobar antes de subir
python tools/check.py
```

Colores disponibles: azul, violeta, verde, ambar, rojo, turquesa, rosa y negro (el del perfil).

`update_streak.py` necesita las variables `GITHUB_TOKEN` y `LOGIN`, y no usa dependencias externas.
La Action hace commit en `main`, así que conviene hacer `git pull` antes de editar.
