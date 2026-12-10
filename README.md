# Guardianes del Cantero

Simulador educativo para el CFP 403. Una aprendiz organiza un cantero escolar y busca cosechar tres plantas a partir de decisiones sobre riego y refugios para insectos benéficos.

El [documento de diseño](docs/Guardianes_del_Cantero_GDD.pdf) describe el ciclo de juego y las preguntas para la coordinación.

## Ejecutar desde el código

```bash
python -m pip install -r requirements.txt
python src/huerta.py
```

- Flechas o clic para elegir una parcela.
- S siembra, A riega, F coloca el refugio y C cosecha.
- Enter avanza un día, R reinicia y Esc cierra el juego.

## Compilar en Windows

Con Python 3.12 instalado, ejecutar `./scripts/build_windows.ps1` en PowerShell.
El script prueba el arranque del ejecutable antes de generar `dist/GuardianesDelCantero-Windows.zip`.

## Archivos del proyecto

- `src/` contiene el código Python.
- `assets/sprites/` y `assets/audio/` guardan los recursos del juego.
- `docs/` contiene el documento de diseño.
