# music-search

Asistente musical autohospedado mediante Telegram para buscar
música, gestionar descargas e importar playlists utilizando
slskd, Soulseek y MusicBrainz.

Diseñado para integrarse con bibliotecas musicales propias
y servidores como Music Assistant y Navidrome.

## Características

- Bot de Telegram.
- Búsqueda de canciones, artistas y álbumes.
- Búsquedas exploratorias.
- Importación y descarga de playlists.
- Compatibilidad con enlaces de vídeos y playlists de YouTube.
- Integración con slskd y Soulseek.
- Selección de calidad de audio.
- Compatibilidad con MP3, FLAC, WAV, ALAC y AIFF.
- Organización automática de música lossless y lossy.
- Detección de archivos existentes en la biblioteca.
- Creación y gestión de playlists M3U.
- Cola e historial persistente de descargas.
- Reintentos automáticos.
- Integración con MusicBrainz.
- Caché persistente SQLite.
- Autenticación mediante clave API.
- Notificaciones mediante Telegram.
- Despliegue mediante Docker Compose.

## Guía de uso

Consulta la documentación interactiva del bot:

**[Chuleta del bot de Telegram](https://javikobcn.github.io/music-search/)**

Incluye ejemplos de uso y un tutorial de integración
con Music Assistant.

## Arquitectura

```mermaid
flowchart TD
    U[Usuario] <--> T[Telegram]
    T <--> B[Bot music-search]
    B <--> A[Backend FastAPI]
    A <--> M[MusicBrainz]
    A <--> C[(Cache SQLite)]
    A <--> S[slskd]
    S <--> R[Red Soulseek]
    A --> D[Descargas]
    A --> P[Playlists M3U]
    L[Biblioteca musical] --> A
    D --> X[Servidor musical]
    P --> X
```

El backend y el bot utilizan la misma imagen Docker,
pero se ejecutan como servicios independientes.

Music Assistant y Navidrome son opcionales.

## Requisitos

- Docker.
- Docker Compose v2.
- Una instancia funcional de slskd.
- Una cuenta de Soulseek configurada en slskd.
- Un bot de Telegram.
- Espacio de almacenamiento para la música.
- Acceso a Internet desde los contenedores.

No es necesario instalar Python directamente en el host.

YouTube Data API es opcional.

## Instalación

### 1. Obtener el proyecto

```bash
git clone https://github.com/javikobcn/music-search.git
cd music-search
```

También puedes descargar el repositorio como archivo ZIP
desde GitHub.

### 2. Crear el archivo de configuración

```bash
cp .env.example .env
chmod 600 .env
```

Edita `.env` con tus propias credenciales y rutas.

No compartas ni publiques este archivo.

### 3. Configurar slskd

Configura la dirección HTTP de tu instancia de slskd
y sus credenciales de acceso a la API.

Ejemplo:

```dotenv
SLSKD_URL=http://192.168.1.100:5030
SLSKD_USERNAME=your_username
SLSKD_PASSWORD=your_password
```

La dirección debe ser accesible desde el contenedor
music-search.

No utilices localhost para acceder a otro contenedor.

Configura también la ruta de descargas de slskd para que
music-search pueda acceder a los mismos archivos.

Si ambos servicios utilizan redes Docker independientes,
deberás configurar una conexión de red entre ellos o
utilizar una dirección accesible desde ambos contenedores.

### 4. Configurar Telegram

1. Abre Telegram y busca @BotFather.
2. Utiliza el comando /newbot.
3. Crea un bot y guarda el token proporcionado.
4. Obtén tu identificador numérico de usuario de Telegram.
5. Introduce ambos valores en .env.

```dotenv
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_ALLOWED_USER_ID=your_numeric_user_id
```

El bot restringe el acceso al usuario configurado.

Se recomienda utilizarlo mediante una conversación privada.

No ejecutes dos instancias del bot utilizando simultáneamente
el mismo token de Telegram.

### 5. Configurar la autenticación del backend

Genera una clave aleatoria:

```bash
openssl rand -hex 32
```

Introduce el resultado en:

```dotenv
MUSIC_SEARCH_API_KEY=your_generated_secret
```

Docker Compose proporciona automáticamente esta clave
al backend y al bot.

Genera otra clave independiente para el webhook de slskd:

```bash
openssl rand -hex 32
```

```dotenv
SLSKD_WEBHOOK_TOKEN=your_generated_webhook_secret
```

No reutilices la misma clave para ambos servicios.

### 6. Configurar las carpetas

Ejemplo:

```dotenv
MUSIC_SEARCH_DATA_DIR=./data
SLSKD_DOWNLOADS_DIR=/srv/music/slskd
MUSIC_LIBRARY_DIR=/srv/music
MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX=../slskd
```

Crea las carpetas necesarias y comprueba sus permisos
antes de iniciar los contenedores.

La carpeta de descargas debe corresponder al almacenamiento
que utiliza slskd.

La biblioteca musical se monta en modo de solo lectura,
excepto el directorio PLAYLISTS, que necesita escritura.

### 7. Configuración opcional de YouTube

Para habilitar la importación mediante enlaces de YouTube,
crea una clave de YouTube Data API v3 en Google Cloud:

https://console.cloud.google.com/

Introduce la clave en:

```dotenv
YOUTUBE_API_KEY=your_youtube_api_key
```

Si no deseas utilizar YouTube, deja el valor vacío:

```dotenv
YOUTUBE_API_KEY=
```

El resto de funcionalidades continuará disponible.

YouTube se utiliza para obtener información de vídeos
y playlists. Las búsquedas y descargas de música se
realizan mediante slskd.

### 8. Iniciar music-search

Valida primero la configuración:

```bash
docker compose config --quiet
```

Descarga la imagen oficial:

```bash
docker compose pull
```

Inicia los servicios:

```bash
docker compose up -d
```

Comprueba su estado:

```bash
docker compose ps
```

Consulta los registros:

```bash
docker compose logs -f
```

Abre Telegram y comienza una conversación con tu bot.

## Instalación mediante Portainer

También puedes instalar music-search mediante un stack
de Portainer.

1. Accede a Stacks.
2. Selecciona Add stack.
3. Asigna un nombre, por ejemplo music-search.
4. Copia el contenido de docker-compose.yml.
5. Configura las variables de entorno de .env.example.
6. Comprueba las rutas y credenciales.
7. Despliega el stack.

Se recomienda utilizar rutas absolutas para todos los
directorios de almacenamiento cuando se utiliza Portainer.

## Variables de entorno

| Variable | Descripción | Valor predeterminado |
| --- | --- | --- |
| SLSKD_URL | Dirección de la API de slskd | Obligatoria |
| SLSKD_USERNAME | Usuario de slskd | Obligatoria |
| SLSKD_PASSWORD | Contraseña de slskd | Obligatoria |
| SLSKD_WEBHOOK_TOKEN | Clave independiente del webhook | Configurar para notificaciones |
| TELEGRAM_BOT_TOKEN | Token del bot de Telegram | Obligatoria |
| TELEGRAM_ALLOWED_USER_ID | Usuario de Telegram autorizado | Obligatoria |
| MUSIC_SEARCH_API_KEY | Clave privada del backend | Obligatoria |
| YOUTUBE_API_KEY | Clave de YouTube Data API | Opcional |
| MUSIC_SEARCH_DATA_DIR | Almacenamiento persistente | ./data |
| SLSKD_DOWNLOADS_DIR | Directorio compartido con slskd | Obligatoria |
| MUSIC_LIBRARY_DIR | Biblioteca musical | Obligatoria |
| MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX | Ruta relativa desde PLAYLISTS a las descargas | ../slskd |
| MUSIC_SEARCH_BIND_IP | Dirección de publicación del backend | 127.0.0.1 |
| MUSIC_SEARCH_PORT | Puerto HTTP en el host | 8086 |
| TZ | Zona horaria | UTC |

La variable interna MUSIC_SEARCH_API_URL se configura
automáticamente mediante Docker Compose.

## Organización del almacenamiento

Estructura de ejemplo en el host:

```text
/srv/music/
├── slskd/
│   ├── normal/
│   │   └── playlists/
│   ├── lossless/
│   │   └── playlists/
│   ├── incomplete/
│   └── playlists_pending/
├── PLAYLISTS/
│   └── Mi playlist.m3u
└── Coleccion musical/
```

Rutas internas de los contenedores:

| Ruta | Función |
| --- | --- |
| /downloads | Descargas compartidas con slskd |
| /downloads/normal | Música con pérdida |
| /downloads/lossless | Música sin pérdida |
| /downloads/incomplete | Descargas incompletas |
| /downloads/playlists_pending | Playlists pendientes |
| /library | Biblioteca musical existente |
| /library/PLAYLISTS | Archivos M3U |
| /app/data | Datos persistentes |

music-search necesita permisos de escritura en las
descargas, los datos persistentes y PLAYLISTS.

## Playlists M3U

Las playlists utilizan rutas relativas para facilitar
su integración con servidores musicales.

Ejemplo:

```text
#EXTM3U
../slskd/lossless/Artista - Cancion.flac
```

Si las descargas se encuentran en otra carpeta dentro
de la biblioteca:

```dotenv
MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX=../downloads
```

También es posible configurar otras rutas relativas.

La ruta debe corresponder a la estructura que utiliza
el reproductor o servidor musical, no solamente a las
rutas internas de los contenedores de music-search.

El valor predeterminado conserva la compatibilidad con
las instalaciones que utilizan ../slskd.

Si cambias el prefijo en una instalación existente,
revisa también las rutas de las playlists ya creadas.

## Integración con Music Assistant y Navidrome

Configura tu servidor musical para que tenga acceso a:

- La biblioteca musical.
- Las descargas de slskd.
- Las carpetas normal y lossless.
- El directorio PLAYLISTS.

El servidor musical debe poder resolver correctamente
las rutas relativas contenidas en los archivos M3U.

Consulta el tutorial disponible en:

https://javikobcn.github.io/music-search/

## Integración con MusicBrainz

El cliente de MusicBrainz incorpora mecanismos para reducir
las consultas externas y mejorar la disponibilidad:

- Intervalo mínimo de 1,1 segundos entre peticiones por proceso.
- Hasta cinco intentos ante errores HTTP temporales.
- Espera exponencial entre reintentos.
- Compatibilidad con la cabecera Retry-After.
- Caché persistente mediante SQLite.
- Caducidad de resultados de siete días.
- Máximo de 5.000 consultas almacenadas.
- Exclusión de respuestas erróneas de la caché.
- Continuidad del servicio si falla la base de datos.

La base de datos se crea automáticamente en:

```text
/app/data/musicbrainz_cache.db
```

El historial de descargas se almacena en:

```text
/app/data/downloads.json
```

Conserva el directorio de datos entre actualizaciones.

## Seguridad

El backend utiliza autenticación mediante la cabecera:

```text
X-API-Key
```

Las operaciones protegidas requieren la clave configurada
en MUSIC_SEARCH_API_KEY.

El endpoint raíz de disponibilidad permanece accesible
sin autenticación.

El webhook de mensajes privados de slskd utiliza una
clave independiente:

```text
POST /slskd/private-message

X-SLSKD-Webhook-Token
```

La publicación HTTP del backend está restringida por
defecto a 127.0.0.1.

Si slskd necesita acceder al webhook desde otro contenedor
o equipo, configura una red privada accesible entre
ambos servicios.

No publiques directamente el backend en Internet.

Si necesitas acceso remoto, utiliza una VPN o una
conexión HTTPS correctamente protegida.

Nunca compartas:

- El archivo .env.
- Tokens de Telegram.
- Contraseñas de slskd.
- Claves API.
- Bases de datos o historiales personales.

## Notificaciones de mensajes privados de Soulseek

Opcionalmente, slskd puede enviar los mensajes privados
recibidos a music-search para notificarlos mediante Telegram.

Añade esta configuración a slskd.yml, integrándola
en la sección integrations existente:

```yaml
integrations:
  webhooks:
    telegram_private_message:
      on:
        - PrivateMessageReceived
      call:
        url: http://music-search:8080/slskd/private-message
        headers:
          - name: X-SLSKD-Webhook-Token
            value: YOUR_WEBHOOK_SECRET
      timeout: 15000
      retry:
        attempts: 3
```

Sustituye YOUR_WEBHOOK_SECRET por el mismo valor
configurado en SLSKD_WEBHOOK_TOKEN.

El ejemplo presupone que slskd y music-search
comparten una red Docker.

Si utilizan redes independientes, configura una dirección
privada del host que sea accesible desde slskd y publica
el puerto del backend en dicha dirección.

Ejemplo de destino:

    http://192.168.1.50:8086/slskd/private-message

La dirección IP es únicamente un ejemplo.

No es necesario abrir puertos en el router.

El webhook admite mensajes JSON planos y anidados.
La autenticación es independiente de MUSIC_SEARCH_API_KEY.

El timeout está expresado en milisegundos.
Los reintentos pueden producir notificaciones duplicadas.

Documentación oficial de slskd:

https://github.com/slskd/slskd/blob/master/docs/config.md#webhooks

## Comprobar el backend

Desde el host Docker:

```bash
curl http://127.0.0.1:8086/
```

Para consultar la cola de descargas, utilizando
tu propia clave API:

```bash
curl -H "X-API-Key: TU_CLAVE" \
  http://127.0.0.1:8086/queue
```

## Actualización

Antes de actualizar, realiza una copia de seguridad
de la configuración y del directorio de datos.

```bash
docker compose pull
docker compose up -d
```

Comprueba los registros después de actualizar:

```bash
docker compose logs --tail=100
```

### Migración desde versiones anteriores

Las versiones con autenticación del backend requieren
configurar MUSIC_SEARCH_API_KEY tanto en el backend
como en el bot.

El bot debe utilizar MUSIC_SEARCH_API_URL para conectar
con el backend.

Conserva tus rutas, credenciales y directorios persistentes.

No elimines la imagen anterior hasta comprobar que
la nueva instalación funciona correctamente.

## Pruebas automatizadas

El proyecto utiliza unittest y dispone de 58 tests
automatizados que cubren:

- Búsquedas y selección de calidad.
- Clasificación de formatos de audio.
- Descargas y playlists.
- Persistencia de trabajos.
- Cliente MusicBrainz.
- Caché SQLite.
- Autenticación del backend.
- Autenticación del webhook.
- Autenticación de las peticiones del bot.
- Configuración opcional de YouTube.
- Portabilidad de las rutas de la biblioteca.
- Generación y lectura de playlists M3U.

Para construir y probar el proyecto desde el código fuente:

```bash
docker build -t music-search:test .

docker run --rm --network none \
  --volume "$PWD/tests:/tests:ro" \
  music-search:test \
  python -m unittest discover -s /tests -v
```

GitHub Actions ejecuta los tests antes de publicar
la imagen Docker oficial.

## Resolución de problemas

| Problema | Comprobación |
| --- | --- |
| El bot no responde | Token, usuario autorizado y registros |
| Error HTTP 401 | Comprueba MUSIC_SEARCH_API_KEY |
| Error HTTP 503 del backend | Comprueba que la clave API esté configurada |
| No conecta con slskd | Dirección, credenciales y red Docker |
| No encuentra archivos | Montajes y permisos de almacenamiento |
| No genera playlists | Permisos de escritura en PLAYLISTS |
| Las playlists no se reproducen | Prefijo M3U y rutas del servidor musical |
| YouTube no funciona | Configuración de YouTube Data API |

## Tecnologías

- Python 3.12
- FastAPI
- Telegram Bot API
- slskd / Soulseek
- MusicBrainz
- SQLite
- Mutagen
- Docker
- GitHub Actions

## Colaboraciones

Las sugerencias, informes de errores y contribuciones
son bienvenidos mediante GitHub Issues y Pull Requests.

No incluyas credenciales ni datos personales en los
informes de errores.

## Uso responsable

Utiliza music-search únicamente para acceder, descargar
y compartir contenidos para los que dispongas de los
derechos o autorizaciones correspondientes.

music-search es un proyecto independiente y no está
afiliado a Telegram, Soulseek, MusicBrainz, Music Assistant
ni Navidrome.
