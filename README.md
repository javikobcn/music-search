<h1 align="center">music-search</h1>

Asistente musical autohospedado para buscar canciones, álbumes
e importar playlists desde Telegram mediante slskd y Soulseek.

Gestiona tu música desde el móvil e intégrala con tu biblioteca
musical, Music Assistant o Navidrome.

> music-search es un proyecto personal independiente.
> No está afiliado a Telegram, Soulseek, MusicBrainz,
> Music Assistant ni Navidrome.

## Qué hace

- **Canciones:** busca y descarga canciones individuales.
- **Álbumes:** busca artistas y descarga álbumes completos.
- **Búsqueda exploratoria:** descubre canciones, artistas y versiones.
- **Playlists:** importa, descarga, crea y gestiona listas M3U.
- **Calidad de audio:** selecciona entre formatos con pérdida y sin pérdida.
- **YouTube:** importa vídeos y playlists mediante una API opcional.
- **Biblioteca musical:** detecta archivos existentes y organiza las descargas.
- **MusicBrainz:** consulta metadatos con caché persistente y reintentos automáticos.
- **Telegram:** recibe información de las descargas y mensajes privados de Soulseek.
- **Docker:** instalación mediante Docker Compose o Portainer.

---

## Bot de Telegram

Busca música, selecciona la calidad, consulta tus descargas
y gestiona tus playlists directamente desde Telegram.

<p align="center">
  <img src="docs/music-assistant-tutorial.gif"
       alt="Tutorial de music-search e integración con Music Assistant"
       width="750">
</p>

Consulta los comandos y ejemplos disponibles en la
**[chuleta interactiva del bot de Telegram](https://javikobcn.github.io/music-search/)**.

---

## Instalación

Necesitas Docker, Docker Compose v2, una instancia funcional
de slskd y un bot de Telegram.

La instalación utiliza dos archivos en una misma carpeta:
`docker-compose.yml` y `.env`.

### 1. El `docker-compose.yml`

Descarga el archivo [docker-compose.yml](docker-compose.yml)
o copia el siguiente contenido:

```yaml
services:

  music-search:
    image: ghcr.io/javikobcn/music-search:latest
    restart: unless-stopped

    environment:
      MUSIC_SEARCH_API_KEY: "${MUSIC_SEARCH_API_KEY:?Define MUSIC_SEARCH_API_KEY}"
      MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX: "${MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX:-../slskd}"
      SLSKD_URL: ${SLSKD_URL}
      SLSKD_USERNAME: ${SLSKD_USERNAME}
      SLSKD_PASSWORD: ${SLSKD_PASSWORD}
      TZ: ${TZ:-UTC}
      TELEGRAM_BOT_TOKEN: ${TELEGRAM_BOT_TOKEN}
      TELEGRAM_ALLOWED_USER_ID: ${TELEGRAM_ALLOWED_USER_ID}
      SLSKD_WEBHOOK_TOKEN: ${SLSKD_WEBHOOK_TOKEN}

    volumes:
      # Persistent application data
      - "${MUSIC_SEARCH_DATA_DIR:-./data}:/app/data"

      # Shared slskd downloads
      - "${SLSKD_DOWNLOADS_DIR:?Define SLSKD_DOWNLOADS_DIR}:/downloads"

      # Music library (read-only)
      - "${MUSIC_LIBRARY_DIR:?Define MUSIC_LIBRARY_DIR}:/library:ro"

      # Writable playlists directory
      - "${MUSIC_LIBRARY_DIR:?Define MUSIC_LIBRARY_DIR}/PLAYLISTS:/library/PLAYLISTS"

    ports:
      - "${MUSIC_SEARCH_BIND_IP:-127.0.0.1}:${MUSIC_SEARCH_PORT:-8086}:8080"

  telegram-bot:
    image: ghcr.io/javikobcn/music-search:latest
    restart: unless-stopped

    command:
      - python
      - -m
      - app.telegram_bot

    environment:
      TELEGRAM_BOT_TOKEN: ${TELEGRAM_BOT_TOKEN}
      MUSIC_SEARCH_API_KEY: "${MUSIC_SEARCH_API_KEY:?Define MUSIC_SEARCH_API_KEY}"
      MUSIC_SEARCH_API_URL: http://music-search:8080
      TELEGRAM_ALLOWED_USER_ID: ${TELEGRAM_ALLOWED_USER_ID}
      YOUTUBE_API_KEY: ${YOUTUBE_API_KEY:-}
      TZ: ${TZ:-UTC}

    depends_on:
      - music-search
```

El backend y el bot utilizan la misma imagen Docker,
pero funcionan como servicios independientes.

### 2. El `.env`

Crea un archivo `.env` junto al compose utilizando
[.env.example](.env.example) como plantilla.

```dotenv
# slskd configuration
SLSKD_URL=http://your-slskd-host:5030
SLSKD_USERNAME=your_slskd_username
SLSKD_PASSWORD=your_slskd_password
SLSKD_WEBHOOK_TOKEN=your_webhook_token

# Telegram configuration
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_ALLOWED_USER_ID=your_telegram_user_id

# YouTube configuration
YOUTUBE_API_KEY=

# Persistent storage
MUSIC_SEARCH_DATA_DIR=./data

# Shared directories
SLSKD_DOWNLOADS_DIR=/path/to/music/library/slskd
MUSIC_LIBRARY_DIR=/path/to/music/library

# Backend network configuration
MUSIC_SEARCH_BIND_IP=127.0.0.1
MUSIC_SEARCH_PORT=8086

# Time zone
TZ=UTC

# Backend API authentication
# Generate a random secret before starting Docker Compose
MUSIC_SEARCH_API_KEY=

# Relative path from the PLAYLISTS directory
# to the slskd downloads directory
MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX=../slskd
```

Configura tus credenciales de slskd y Telegram,
así como las rutas de almacenamiento.

Para crear el bot, utiliza @BotFather en Telegram
y su comando `/newbot`.

Genera una clave privada para `MUSIC_SEARCH_API_KEY`:

```bash
openssl rand -hex 32
```

Genera otra clave diferente para `SLSKD_WEBHOOK_TOKEN`
si deseas recibir notificaciones de mensajes privados.

**Importante:** no publiques ni compartas tu archivo `.env`.

### 3. Arranca

Desde la carpeta del compose:

```bash
docker compose config --quiet
docker compose pull
docker compose up -d
```

Comprueba que ambos servicios están funcionando:

```bash
docker compose ps
```

### 4. Abre Telegram

Inicia una conversación privada con tu bot.

Consulta la [guía de comandos](https://javikobcn.github.io/music-search/)
para comenzar a buscar música.

### Más opciones

| Opción | Para qué sirve |
|---|---|
| `YOUTUBE_API_KEY` | Habilitar vídeos y playlists de YouTube. Opcional. |
| `MUSIC_SEARCH_DATA_DIR` | Conservar el historial y la caché. |
| `MUSIC_SEARCH_PORT` | Cambiar el puerto HTTP del backend. |
| `MUSIC_SEARCH_BIND_IP` | Dirección de escucha del backend. |
| `MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX` | Adaptar las rutas de las playlists. |
| `TZ` | Configurar la zona horaria. |

La lista completa está en la
[documentación de Docker](docs/DOCKER.md).

### Instalación mediante Portainer

Crea un nuevo stack, copia el contenido de `docker-compose.yml`,
configura las variables de entorno y despliega los servicios.

Se recomienda utilizar rutas absolutas para los directorios
de almacenamiento.

---

## Organización de la música

music-search organiza automáticamente las descargas
según su formato y tipo.

```text
musica/
├── slskd/
│   ├── normal/
│   │   └── playlists/
│   ├── lossless/
│   │   └── playlists/
│   ├── incomplete/
│   └── playlists_pending/
├── PLAYLISTS/
└── Coleccion musical/
```

Las rutas físicas se configuran mediante `.env`.

La biblioteca musical se monta en modo de solo lectura,
excepto el directorio `PLAYLISTS`.

Los archivos M3U utilizan rutas relativas configurables,
facilitando su integración con otros servidores musicales.

---

## Integraciones

- **slskd:** búsquedas y descargas mediante Soulseek.
- **MusicBrainz:** identificación de canciones, artistas y álbumes.
- **YouTube:** importación opcional de vídeos y playlists.
- **Music Assistant:** acceso a la música y playlists generadas.
- **Navidrome:** integración con la biblioteca musical.
- **Telegram:** control del bot y notificaciones.

Para configurar las notificaciones de mensajes privados
de Soulseek, consulta la
[documentación del webhook](docs/DOCKER.md#notificaciones-de-mensajes-privados-de-soulseek).

---

## Mantenimiento

**Actualizar** conservando los datos:

```bash
docker compose pull
docker compose up -d
```

**Copia de seguridad:** conserva el archivo `.env`,
el compose, el directorio de datos persistentes y las playlists.
Detén los servicios antes de copiar los datos para garantizar
su consistencia.

**Problemas frecuentes:**

| Síntoma | Solución |
|---|---|
| El bot no responde | Comprueba el token y el usuario autorizado. |
| Error HTTP 401 | Revisa la clave MUSIC_SEARCH_API_KEY. |
| Error HTTP 503 | Comprueba que la clave API esté configurada. |
| No conecta con slskd | Revisa las credenciales, dirección y red Docker. |
| No encuentra archivos | Comprueba los montajes y permisos. |
| No genera playlists | Revisa los permisos de PLAYLISTS. |
| Las playlists no se reproducen | Comprueba el prefijo M3U. |
| YouTube no funciona | Configura la clave de YouTube Data API. |
| El puerto está ocupado | Cambia MUSIC_SEARCH_PORT. |

Consulta los registros mediante:

```bash
docker compose logs --tail=100
```

---

## Más información

- [Documentación completa de Docker](docs/DOCKER.md).
- [Plantilla de configuración](.env.example).
- [Docker Compose](docker-compose.yml).
- [Chuleta interactiva del bot](https://javikobcn.github.io/music-search/).
- [Imagen oficial en GHCR](https://github.com/javikobcn/music-search/pkgs/container/music-search).
- [Informes de errores y sugerencias](https://github.com/javikobcn/music-search/issues).

## Desarrollo

El proyecto utiliza Python 3.12, FastAPI, SQLite y Docker.

Incluye 58 pruebas automatizadas que verifican las principales
funcionalidades, la seguridad, la caché y las playlists.

GitHub Actions ejecuta las pruebas antes de publicar
la imagen Docker oficial.

## Uso responsable

Utiliza music-search únicamente para acceder, descargar
y compartir contenidos para los que dispongas de los derechos
o autorizaciones correspondientes.
