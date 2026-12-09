# Hate Downloader

[English](README.md)

App de escritorio para buscar, analizar y descargar **media pública** con [yt-dlp](https://github.com/yt-dlp/yt-dlp). Busca en YouTube, en Internet Archive y en enlaces directos de una página.

Es un proyecto personal mantenido por una persona. No es un servicio, no tiene telemetría y no evade DRM, paywalls ni accesos privados.

## Descargar (Windows)

Las releases incluyen un zip con `HateDownloader.exe` para que no haga falta Python.

1. Abrí [Releases](https://github.com/hatemecha/hate-downloader/releases).
2. Descargá `HateDownloader-windows.zip`.
3. Descomprimí y ejecutá `HateDownloader.exe`.

SmartScreen puede advertir porque los binarios no están firmados. FFmpeg sigue siendo necesario para unir audio y video o convertir formatos, y la app puede instalarlo desde **Tools → Dependencies**. YouTube además requiere Deno 2.3+ o Node.js 22+.

## Qué hace

- Descarga un enlace público como video o audio original.
- Cola con progreso, velocidad y tiempo restante.
- Búsqueda en YouTube, Internet Archive y web.
- Analiza un enlace antes de descargar: preset, formato, códec o subtítulos.
- Escanea una página en busca de enlaces directos de video o audio.
- Historial local de descargas.
- Verifica e instala Deno, FFmpeg y aria2c, y actualiza yt-dlp en instalaciones desde código.

## Qué no hace

- Evadir DRM, paywalls o protecciones de sitios.
- Descargar de Netflix, Disney+, Prime Video, Spotify o servicios similares.
- Bajar una playlist o canal completo de una vez (se pega un video por vez).
- Acceder a contenido privado o con restricción de edad salvo que aportes tus propias cookies.

## Correr desde el código

Requiere Python 3.10+ en Windows 10/11, Linux o macOS. Se recomienda 3.12 o 3.13.

```bash
git clone https://github.com/hatemecha/hate-downloader.git
cd hate-downloader
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

En Linux instalá FFmpeg desde el gestor de paquetes. En macOS, con Homebrew.

## Desarrollo

```bash
pip install -r requirements-dev.txt
ruff check .
pytest -q
python run.py --self-test
```

Empaquetado nativo: `pip install ".[build]"` y `python scripts/build_exe.py`.

## Datos y privacidad

Sin telemetría. Solo hace pedidos para búsquedas, análisis, miniaturas, descargas, instalación de herramientas y actualización de yt-dlp desde código. Configuración, historial, logs y herramientas quedan en los directorios de usuario que elige `platformdirs`.

## Límites conocidos

- Los extractores de yt-dlp se rompen cuando los sitios cambian; hay que mantener la app actualizada.
- FFmpeg es obligatorio para conversiones y para unir audio y video separados.
- La búsqueda web necesita DuckDuckGo o una instancia de SearXNG configurada.
- Los binarios comunitarios no están firmados.

## Licencia

MIT para el código propio. El software de terceros incluido tiene sus propios términos en [THIRD_PARTY.md](THIRD_PARTY.md).
