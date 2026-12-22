# Plan de ejecución, Parte 1: preparación y MVP

Base: documento de arquitectura v0.1 (`docs/arquitectura/`). Esta parte cubre la Fase 0 y la Fase 1: temas, cuaderno, actividades manuales, repaso espaciado (FSRS y SM-2), intentos inmutables, uso sin conexión, métricas mínimas, exportación y borrado.

Quedan para la Parte 2, que se redacta cuando la Fase 1 cumpla sus criterios de salida: IA con aprobación humana, conceptos y mapas en SVG, intercalado y transferencia, perfil y experimentos, colaboración.

## 1. Ciclo de trabajo

1. Pega al agente: «Ejecuta la tarea T-B03 de docs/plan/PLAN_PARTE_1.md. Sigue AGENTS.md.» (cambia el id).
2. El agente implementa solo esa tarea y reporta: cambios, pruebas, comandos para ti y discrepancias.
3. Ejecutas lo de «Verifica tú». Si algo falla, pegas la salida al agente y pides corregir esa tarea.
4. Si todo pasa: commit con el id y el título de la tarea, y sigues con la siguiente.

Si el agente no cargó `AGENTS.md`, pega este bloque antes de la tarea:

> Reglas no negociables: 1) sin emojis en el código; 2) sin comandos de terminal (los listas para que yo los ejecute); 3) sin archivos .md; 4) sin comentarios en el código; 5) no reescribir funciones completas, solo cambiar las líneas necesarias; 6) leer el archivo completo antes de editarlo; 7) reportar cada cambio como `Archivo / Línea antes #N / Línea después #N` (archivo nuevo: `Archivo (nuevo) / Línea antes: no existía / Línea después #1-#N`); 8) ante cualquier discrepancia, detenerte y reportar; 9) no tocar estilos salvo que la tarea lo autorice de forma explícita.

## 2. Decisiones técnicas de esta parte

Regístralas como ADR en `docs/adr/` (el agente no puede crear `.md`).

- **ADR-013, sesión y CSRF en el mismo origen.** El cliente usa cookie de sesión HttpOnly y cabecera CSRF. Evita guardar tokens en el navegador, donde un fallo XSS los expondría. Exige mismo origen: proxy de Vite en desarrollo, proxy inverso en producción.
- **ADR-014, estado de repaso por reproducción.** El estado de cada actividad se recalcula reproduciendo todos sus intentos en orden cronológico. Así el resultado no depende del orden de llegada de los lotes ni de reenvíos.
- **ADR-015, SM-2 de línea base.** Variante documentada en T-B06. Es la línea de comparación, no una réplica exacta de ninguna implementación.
- **ADR-016, migraciones generadas por la persona.** Consecuencia de la regla 2 del agente.

## 3. Fase 0: preparación (tú)

### 3.1 Verifica antes de instalar

| Dependencia | Uso | Estado |
| --- | --- | --- |
| `fsrs` (py-fsrs) | Planificador FSRS | Consultada: implementa FSRS-6. Confirma licencia y versión vigente en pypi.org/project/fsrs |
| `python-dotenv` | Cargar `.env` | Candidata, sin verificar |
| `tzdata` | Zonas horarias IANA en Windows | Requerida en Windows para `zoneinfo` / `USE_TZ = True` |
| Dexie | IndexedDB en el cliente | Candidata, sin verificar |
| `vite-plugin-pwa` | Service worker y manifest (verificar compatibilidad con la versión de Vite instalada) | Candidata, sin verificar |
| `fake-indexeddb` | Pruebas del almacenamiento local | Candidata, sin verificar |

Para cada candidata: licencia, fecha de la última versión y si sigue mantenida. Elige también versiones con soporte vigente de Python, Django, PostgreSQL y Node en sus páginas oficiales.

### 3.2 Comandos (Windows PowerShell)

Desde donde quieras crear el proyecto (si usas Git Bash, puedes usar `mkdir -p`, `touch`, `mv`, `cp` y `source .venv/bin/activate`):

```powershell
mkdir sistema-aprendizaje
cd sistema-aprendizaje
git init
New-Item -ItemType Directory -Force docs/arquitectura, docs/plan, docs/adr, infra, backend, frontend
```

Copia `AGENTS.md` a la raíz, este plan a `docs/plan/PLAN_PARTE_1.md` y el documento de arquitectura a `docs/arquitectura/`.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install django djangorestframework "psycopg[binary]" fsrs python-dotenv tzdata pytest pytest-django ruff
django-admin startproject config .
New-Item -ItemType Directory -Force apps/cuenta, apps/cuaderno, apps/conocimiento, apps/practica, apps/planificacion, apps/analitica
New-Item -ItemType File apps/__init__.py
python manage.py startapp cuenta apps/cuenta
python manage.py startapp cuaderno apps/cuaderno
python manage.py startapp conocimiento apps/conocimiento
python manage.py startapp practica apps/practica
python manage.py startapp planificacion apps/planificacion
python manage.py startapp analitica apps/analitica
New-Item -ItemType Directory -Force config/settings
Move-Item config/settings.py config/settings/base.py
New-Item -ItemType File config/settings/__init__.py
pip freeze > requirements.txt
cd ..\frontend
npm create vue@latest .
npm install
npm install dexie
npm install -D vite-plugin-pwa fake-indexeddb
cd ..
```

Opciones de `create vue`: TypeScript sí, JSX no, Vue Router sí, Pinia sí, Vitest sí, pruebas end-to-end no, ESLint sí, Prettier sí. Si la herramienta ofrece otras, elige las equivalentes.

No ejecutes `migrate` hasta terminar T-B01: el modelo de usuario propio debe existir antes de la primera migración.

### 3.3 Salida de la Fase 0

La estructura existe, `AGENTS.md` está en la raíz y el plan y la arquitectura están en `docs/`. Haz el primer commit después de T-B01, cuando ya exista `.gitignore`.

## 4. Backend

### T-B01 Base del proyecto y modelo de usuario

- **Depende de:** Fase 0.
- **Crear:** `config/settings/dev.py` y `prod.py`; `config/salud.py`; `apps/cuenta/models.py` con `Usuario(AbstractUser)` sin campos nuevos; `infra/docker-compose.yml` (servicio `db` con PostgreSQL, puerto `5432:5432` expuesto al host, `healthcheck`, volumen y credenciales desde `.env`; la versión mayor de PostgreSQL la indica la persona); `.env.example`; `.gitignore` en la raíz (entornos virtuales, `node_modules`, `.env`, cachés, `dist`); `backend/pytest.ini` (`DJANGO_SETTINGS_MODULE = config.settings.dev`); `backend/ruff.toml`; `backend/tests/test_arranque.py`.
- **Modificar:** `config/settings/base.py` (ajustar `BASE_DIR` a la nueva profundidad; cargar `.env` de la raíz con python-dotenv; `INSTALLED_APPS` con `rest_framework` y las seis apps como `apps.<nombre>`; `AUTH_USER_MODEL = "cuenta.Usuario"`; base de datos PostgreSQL desde variables de entorno; `USE_TZ = True`, `TIME_ZONE = "UTC"`, `LANGUAGE_CODE = "es"`; `REST_FRAMEWORK` con `SessionAuthentication`, permiso `IsAuthenticated` por defecto, solo renderizador JSON, paginación `LimitOffsetPagination` y `DEFAULT_THROTTLE_RATES = {"login": "10/minute"}`); `manage.py`, `config/asgi.py` y `config/wsgi.py` (módulo de ajustes `config.settings.dev`); cada `apps/<nombre>/apps.py` (`name = "apps.<nombre>"`); `config/urls.py` (ruta `api/salud/`).
- **`prod.py`:** `DEBUG = False`; cookies de sesión y CSRF seguras; `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, redirección SSL y HSTS leídos de variables de entorno.
- **Salud:** `GET /api/salud/` es público (`AllowAny`) y devuelve `{"estado": "ok"}` sin tocar la base de datos.
- **Criterios:** la configuración carga sin errores; la prueba de arranque verifica la ruta de salud; los cuatro archivos de configuración existen.
- **Verifica tú:**

```powershell
Copy-Item .env.example .env
docker compose --env-file .env -f infra/docker-compose.yml up -d db
cd backend
python manage.py makemigrations cuenta
python manage.py migrate
python manage.py createsuperuser
pytest -q
ruff check .
```

### T-B02 Autenticación por sesión

- **Depende de:** T-B01.
- **Crear:** `apps/cuenta/serializers.py`, `apps/cuenta/urls.py`, `apps/cuenta/tests/test_sesion.py`.
- **Modificar:** `apps/cuenta/views.py`, `config/urls.py` (incluir `api/` con las rutas de `cuenta`).
- **Endpoints:**
  - `GET /api/sesion/csrf/` (`AllowAny`, fija la cookie CSRF).
  - `POST /api/sesion/login/` (`AllowAny`, decorada explícitamente con `@method_decorator(csrf_protect, name="dispatch")` para que DRF exija `X-CSRFToken` aunque el usuario sea anónimo) con `usuario` y `clave`.
  - `POST /api/sesion/logout/` (requiere sesión y CSRF).
  - `GET /api/sesion/` (`AllowAny`, devuelve `{"autenticado": bool, "usuario": str | null}`).
- **Límite de intentos:** `ScopedRateThrottle` con ámbito `login` a 10 por minuto.
- **Criterios:** login correcto e incorrecto; el login sin cabecera CSRF falla (403); un endpoint protegido sin sesión responde 403; logout cierra la sesión; el límite de intentos se aplica.
- **Verifica tú:** `cd backend; pytest apps/cuenta -q; ruff check .`

### T-B03 Módulo conocimiento: Tema

- **Depende de:** T-B02.
- **Crear:** `apps/conocimiento/{models,serializers,views,urls,servicios}.py` y `apps/conocimiento/tests/test_temas.py`.
- **Modelo `Tema`:** `usuario` (FK a `AUTH_USER_MODEL`), `nombre` (200), `objetivo` (texto), `fecha_objetivo` (fecha, opcional), `retencion_deseada` (decimal, por defecto 0.90, entre 0.70 y 0.99), `archivado` (booleano), `creado`.
- **API:** CRUD en `/api/temas/`. `DELETE /api/temas/<id>/` archiva (`archivado = True`, sin borrar el registro) y devuelve `204`; también se puede archivar/desarchivar vía `PATCH`. Solo los temas del usuario autenticado.
- **Servicios públicos:** `obtener_tema(usuario, tema_id)` y `listar_temas(usuario)`; devuelven objetos simples (dataclass), no instancias del modelo.
- **Criterios:** validaciones de rango y de fecha; un usuario no ve ni modifica temas de otro.
- **Verifica tú:** `cd backend; python manage.py makemigrations conocimiento; python manage.py migrate; pytest apps/conocimiento -q`

### T-B04 Módulo cuaderno: Apunte y versiones

- **Depende de:** T-B03.
- **Crear:** `apps/cuaderno/{models,serializers,views,urls,servicios}.py` y `apps/cuaderno/tests/test_apuntes.py`.
- **Modelos:** `Apunte` (`usuario`, `tema` obligatorio como `"conocimiento.Tema"`, `titulo`, `contenido`, `version` entero desde 1, `privado` booleano, `creado`, `modificado`) y `VersionApunte` (`apunte`, `version`, `contenido`, `fecha`).
- **Creación y edición con control de versión:** al crear el apunte (versión 1), se guarda también una `VersionApunte` con `version = 1` en la misma transacción. La actualización exige `version_base`. Si no coincide con la versión actual responde 409 con `{"codigo": "conflicto_de_version", "detalle": "...", "actual": {...}}` y no escribe. Si coincide, incrementa `version` y guarda una `VersionApunte` con el contenido nuevo. Todo en una transacción. Validar que `tema` pertenezca al usuario usando `apps.conocimiento.servicios.obtener_tema`.
- **API:** `/api/apuntes/` (filtros `tema` y `modificado_desde` implementados manualmente en `get_queryset()`), detalle y `/api/apuntes/<id>/versiones/` (solo lectura).
- **Criterios:** conflicto detectado; dos actualizaciones sucesivas con la misma `version_base` producen exactamente una escritura; aislamiento entre usuarios; el contenido no aparece en logs.
- **Verifica tú:** `cd backend; python manage.py makemigrations cuaderno; python manage.py migrate; pytest apps/cuaderno -q`

### T-B05 Módulo practica: Actividad e Intento

- **Depende de:** T-B04.
- **Crear:** `apps/practica/{models,serializers,views,urls,servicios}.py` y `apps/practica/tests/test_actividades.py`, `test_intentos.py`.
- **`Actividad`:** `usuario`, `tema` (`"conocimiento.Tema"`), `tipo` (`pregunta_respuesta`, `completar`, `respuesta_libre`), `enunciado`, `respuesta_esperada`, `criterios` (texto, opcional), `estado` (`candidata`, `aprobada`, `archivada`; por defecto `aprobada`, en esta parte solo se usan `aprobada` y `archivada`), `apunte_origen` (opcional, `"cuaderno.Apunte"`), `creado`. Validar vía `servicios.py` de `conocimiento` y `cuaderno` que `tema` y `apunte_origen` (si se indica, del mismo tema) pertenezcan al usuario.
- **`Intento`:** `id` (UUID, clave primaria que envía el cliente, sin valor por defecto), `usuario`, `actividad`, `momento` (fecha y hora con zona), `respuesta` (texto), `resultado` (1 a 4), `confianza_previa` (1 a 5, opcional), `tiempo_ms` (entero no negativo), `nivel_ayuda` (0 a 3), `tipo_error` (`conceptual`, `procedimental`, `descuido`; opcional), `sesion` (UUID), `recibido_en`.
- **Append-only:** `save()` falla si el intento ya existe en BD o no es creación nueva; la API no ofrece `PUT`, `PATCH` ni `DELETE` (405).
- **Validaciones:** `momento` no puede estar más de 5 minutos en el futuro; la actividad debe pertenecer al usuario.
- **API:** CRUD de `/api/actividades/` (`DELETE` archiva poniendo `estado = "archivada"`, sin borrar; también modificable vía `PATCH`); `POST` y `GET` de `/api/intentos/`.
- **Criterios:** todas las validaciones; reenviar el mismo `id` no crea un segundo intento; intentar actualizar falla.
- **Verifica tú:** `cd backend; python manage.py makemigrations practica; python manage.py migrate; pytest apps/practica -q`

### T-B06 Planificación: puerto y adaptador SM-2

- **Depende de:** T-B05.
- **Crear:** `apps/planificacion/puerto.py`, `apps/planificacion/sm2.py`, `apps/planificacion/registro.py`, `apps/planificacion/tests/test_sm2.py`.
- **Puerto `PlanificadorDeRepaso` (Protocol):** `nombre`; `estado_inicial(momento) -> dict`; `revisar(estado, resultado, momento) -> dict`; `proximo_repaso(estado) -> datetime`. Funciones puras, sin base de datos. `registro.crear_planificador(nombre, retencion_deseada)` devuelve el adaptador; SM-2 ignora la retención.
- **Mapeo de resultado a calidad q:** 1 (otra vez) → 1; 2 (difícil) → 3; 3 (bien) → 4; 4 (fácil) → 5.
- **SM-2 de línea base:** estado inicial `repeticiones = 0`, `intervalo = 0`, `ef = 2.5`. Si q >= 3: intervalo = 1 si `repeticiones == 0`; 6 si `repeticiones == 1`; `piso(intervalo_previo * ef + 0.5)` en otro caso (calculado con el `ef` anterior a la actualización); luego `repeticiones += 1` y `ef = max(1.3, ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)))`. Si q < 3: `repeticiones = 0`, `intervalo = 1`, `ef` sin cambios. Próximo repaso = momento + `intervalo` días.
- **Prueba con valores fijos:**
  - Secuencia bien, bien, bien, fácil, otra vez, bien: intervalos 1, 6, 15, 38, 1, 1; `ef` tras cada paso 2.5, 2.5, 2.5, 2.6, 2.6, 2.6 (comparar con tolerancia).
  - Un solo «difícil» desde el estado inicial: intervalo 1 y `ef` 2.36.
- **Criterios:** las pruebas anteriores; el adaptador no importa Django ni toca la base de datos.
- **Verifica tú:** `cd backend; pytest apps/planificacion -q; ruff check .`

### T-B07 Planificación: adaptador FSRS

- **Depende de:** T-B06.
- **Antes de escribir:** leer el código fuente del paquete `fsrs` instalado en `backend/.venv/Lib/site-packages/fsrs/` usando la herramienta de lectura de archivos (sin ejecutar comandos en terminal). No asumir nombres de clases ni de métodos de otras versiones. Si algo no coincide con lo que pide esta tarea, detenerse (regla 8).
- **Crear:** `apps/planificacion/fsrs_adaptador.py` y `apps/planificacion/tests/test_fsrs.py`.
- **Modificar:** `apps/planificacion/registro.py` para registrar `"fsrs"`.
- **Requisitos:** el estado es un `dict` serializable en JSON (la tarjeta de la biblioteca convertida con su serialización); `retencion_deseada` se pasa como retención solicitada del planificador; el resultado 1 a 4 se mapea por nombre a la calificación de la biblioteca (otra vez, difícil, bien, fácil), no por número; si la biblioteca ofrece aleatoriedad en los intervalos, se desactiva: la reconstrucción debe ser determinista. Si no se puede desactivar, detenerse.
- **Criterios:** el estado ida y vuelta por JSON no cambia; mismo historial, mismo resultado; para un mismo estado, el próximo repaso tras «fácil» no es anterior al de «bien», este no es anterior al de «difícil», y este no es anterior al de «otra vez».
- **Verifica tú:** `cd backend; pytest apps/planificacion -q`

### T-B08 Estado de repaso, lotes y cola

- **Depende de:** T-B07.
- **Crear:** `apps/planificacion/{models,servicios}.py`, `apps/practica/management/commands/reconstruir_estados.py` (con `__init__.py` en las carpetas necesarias) y pruebas en `apps/planificacion/tests/test_estado.py` y `apps/practica/tests/test_lote_y_cola.py`.
- **Modificar:** `apps/practica/servicios.py`, `apps/practica/views.py`, `apps/practica/urls.py`, `config/settings/base.py` (`ALGORITMO_PLANIFICADOR`, por defecto `"fsrs"`).
- **`planificacion.EstadoDeRepaso`:** `usuario`, `actividad` (`"practica.Actividad"`), `algoritmo`, `version_parametros` (texto, `"default"`), `estado` (JSON), `proximo_repaso`, `calculado_en`. Único por usuario, actividad y algoritmo.
- **`planificacion.servicios`:** `reconstruir_estado(usuario_id, actividad_id, retencion_deseada, eventos)` donde `eventos` es una lista de `(momento, resultado)`; ordena por `momento`, aplica el planificador desde el estado inicial y hace upsert del estado; `vencidas_hasta(usuario_id, limite)` e `ids_con_estado(usuario_id)` filtrando por `settings.ALGORITMO_PLANIFICADOR`. `planificacion` no importa `practica` (usa `actividad_id` / `usuario_id`).
- **`practica.servicios`:**
  - `registrar_lote(usuario, intentos)` inserta cada intento en su propio `transaction.atomic()` (savepoint). Para detectar `duplicado` vs `rechazado` ante un `id` existente, compara: `actividad_id`, `momento` (normalizado a UTC), `respuesta`, `resultado`, `confianza_previa`, `tiempo_ms`, `nivel_ayuda`, `tipo_error` y `sesion`. Si todos coinciden es `duplicado`; si alguno difiere es `rechazado`. Reconstruye una sola vez el estado de cada actividad afectada y devuelve `{"aceptados": [ids], "duplicados": [ids], "rechazados": [{"id", "motivo"}]}`.
  - `POST /api/intentos/` (creación individual) también reconstruye el estado de la actividad afectada.
  - `cola(usuario, ahora, dias_adelante, limite_nuevas)` excluye actividades con `estado != "aprobada"` y actividades cuyo `Tema` esté `archivado`.
- **Endpoints:** `POST /api/intentos/lote/` (hasta 200 intentos por lote); `GET /api/cola/?dias=2&limite_nuevas=10`, que devuelve `{"generada_en", "items": [{"actividad": {...}, "proximo_repaso": ..., "nueva": bool}]}` con las vencidas hasta ahora más `dias` y las actividades aprobadas sin estado, hasta `limite_nuevas`.
- **Comando `reconstruir_estados`:** recalcula todos los estados y escribe cuántos cambiaron. En una segunda ejecución debe escribir 0.
- **Criterios:** enviar el mismo lote dos veces deja el mismo estado; permutar el orden de los intentos de un lote o repartirlos en varios lotes deja el mismo estado; un lote mixto con elementos inválidos acepta los válidos; no se aceptan actividades de otro usuario.
- **Verifica tú:**

```powershell
cd backend
python manage.py makemigrations planificacion practica
python manage.py migrate
pytest -q
python manage.py reconstruir_estados
python manage.py reconstruir_estados
```

### T-B09 Métricas mínimas

- **Depende de:** T-B08.
- **Crear:** `apps/analitica/{servicios,views,urls}.py` y `apps/analitica/tests/test_metricas.py`; añadir en `apps/practica/servicios.py` `intentos_para_metricas(usuario, tema_id=None)` que devuelve filas simples.
- **Endpoint:** `GET /api/metricas/resumen/?tema=<id>` (si se pasa `tema`, validar que exista y pertenezca al usuario o responder 404).
- **Definiciones:**
  - **Retención diferida a 1, 7 y 30 días (acumulativa):** de los intentos cuyo intervalo desde el intento anterior de la misma actividad es $\ge 1$, $\ge 7$ y $\ge 30$ días respectivamente, la proporción con `resultado >= 2`; devolver también el número de casos.
  - **Calibración:** para cada nivel de `confianza_previa` (1 a 5), la tasa de `resultado >= 2` y el número de casos.
  - **Errores recurrentes:** actividades con dos o más intentos del mismo `tipo_error`, con el conteo por tipo.
- **Criterios:** conjuntos de datos pequeños con resultados calculados a mano en las pruebas; sin datos devuelve ceros, no errores.
- **Verifica tú:** `cd backend; pytest apps/analitica -q`

### T-B10 Exportar y borrar todos los datos

- **Depende de:** T-B09.
- **Crear:** `apps/cuenta/servicios.py` y `apps/cuenta/tests/test_datos.py`; en cada módulo (`conocimiento`, `cuaderno`, `practica`, `planificacion`), en `servicios.py`, las funciones `exportar_datos_de_usuario(usuario)` y `borrar_datos_de_usuario(usuario)`.
- **Endpoints:** `GET /api/cuenta/exportar/` devuelve un JSON con temas, apuntes, versiones, actividades, intentos y estados de repaso del usuario; `POST /api/cuenta/borrar-datos/` con `{"confirmacion": "BORRAR TODO"}` borra todo lo anterior del usuario en una transacción (en orden inverso a las dependencias: `planificacion` -> `practica` -> `cuaderno` -> `conocimiento`, sin borrar la cuenta de usuario).
- **Criterios:** una prueba recorre los modelos de todas las apps que tienen un campo `usuario` y verifica que aparecen en la exportación y desaparecen tras el borrado, de modo que un modelo nuevo sin cubrir haga fallar la prueba; sin la confirmación exacta no se borra nada.
- **Verifica tú:** `cd backend; pytest apps/cuenta -q`

### T-B11 Pruebas transversales

- **Depende de:** T-B10.
- **Crear:** `backend/tests/test_fronteras.py`, `backend/tests/test_aislamiento.py`.
- **Fronteras:** analiza con `ast` los archivos de cada app (excluyendo `tests/` y `migrations/`). Los imports entre apps solo pueden apuntar a `apps.<otra>.servicios`. Si no hay ninguno que viole la regla, la prueba pasa; si el agente encuentra violaciones existentes, reporta en lugar de relajar la regla.
- **Aislamiento:** para cada endpoint de lista y de detalle, crea datos de dos usuarios y verifica que el segundo no ve ni modifica los del primero.
- **Verifica tú:** `cd backend; pytest -q; ruff check .`

## 5. Frontend

### T-F01 Base del cliente

- **Depende de:** T-B02.
- **Crear:** `src/api/cliente.ts`, `src/api/tipos.ts`, `src/stores/sesion.ts`, pruebas en `src/api/__tests__/cliente.spec.ts`.
- **Modificar:** `vite.config.ts` (proxy de `/api` a `http://localhost:8000`), `src/router/index.ts` (rutas `/login`, `/`, `/temas`, `/temas/:id`, `/repaso`, `/metricas`, `/ajustes`, con vistas vacías), `src/main.ts` si hace falta.
- **Cliente HTTP:** `fetch` con credenciales del mismo origen; en métodos distintos de `GET`, `HEAD` y `OPTIONS` añade `X-CSRFToken` leído de la cookie `csrftoken`; los errores de la API se convierten en `ErrorApi` con `codigo`, `detalle` y `estado`.
- **Criterios:** pruebas con `fetch` simulado: cabecera CSRF solo en métodos de escritura, conversión de errores, respuesta 409 conserva el cuerpo.
- **Verifica tú:** `cd frontend; npm run test:unit -- --run; npm run type-check; npm run lint`

### T-F02 Inicio de sesión y guardia

- **Depende de:** T-F01.
- **Crear:** `src/modulos/ajustes/VistaLogin.vue`, `src/router/guardia.ts`, prueba de la guardia.
- **Modificar:** `src/router/index.ts`.
- **Comportamiento:** antes del primer login (o al iniciar el store si falta la cookie `csrftoken`), llamar a `GET /api/sesion/csrf/`. Sin sesión, toda ruta salvo `/login` redirige a `/login`; con sesión, `/login` redirige a `/`; si el servidor responde 403 durante el uso, marcar `autenticado = false` en el store y redirigir a `/login` sin borrar datos locales (evitando bucles de redirección). Sin estilos.
- **Verifica tú:** pruebas del frontend y, a mano, iniciar y cerrar sesión con el superusuario creado.

### T-F03 Temas y apuntes

- **Depende de:** T-F02, T-B04.
- **Crear:** `src/modulos/cuaderno/{VistaTemas,VistaTema,EditorApunte}.vue`, `src/stores/temas.ts`, `src/stores/apuntes.ts`, `src/modulos/cuaderno/conflicto.ts` y sus pruebas.
- **Comportamiento:** lista y creación de temas (nombre, objetivo, fecha objetivo, retención deseada); detalle de tema con sus apuntes; editor de apuntes con `textarea`; al guardar envía `version_base`; ante un 409 muestra ambas versiones y dos botones («Conservar la mía», que reintenta enviando `version_base: actual.version`, y «Usar la del servidor», que reemplaza el contenido local y actualiza `version_base` a `actual.version`). La lógica de conflicto vive en `conflicto.ts` como funciones puras con pruebas.
- **Verifica tú:** pruebas del frontend y, a mano, crear un tema y un apunte, editarlo desde dos pestañas y comprobar el aviso de conflicto.

### T-F04 Actividades manuales

- **Depende de:** T-F03, T-B05.
- **Crear:** `src/modulos/practica/{VistaActividades,FormularioActividad}.vue`, `src/stores/actividades.ts`.
- **Comportamiento:** crear actividades de tipo pregunta-respuesta, completar o respuesta libre; asociarlas opcionalmente a un apunte del mismo tema; listarlas por tema y archivarlas.
- **Verifica tú:** pruebas y, a mano, crear cinco actividades en un tema.

### T-F05 Almacenamiento local

- **Depende de:** T-F01.
- **Crear:** `src/local/bd.ts`, `src/local/operaciones.ts`, `src/local/__tests__/operaciones.spec.ts`.
- **Tablas (Dexie):** `cola` (actividad y `proximo_repaso`), `intentos_pendientes` (carga completa del intento, `estado` pendiente o enviado), `apuntes_pendientes` (edición con `version_base`), `meta` (`ultimo_sync`, `total_enviados`).
- **Funciones:** `guardarIntentoLocal` (cuando el resultado es $\ge 2$, retira esa actividad de `cola` local para que no reaparezca si se recarga sin conexión), `listarPendientes`, `marcarEnviados(ids)`, `reemplazarCola(items)` (excluyendo actividades que ya tengan intentos en `intentos_pendientes`), `siguienteDeCola(ahora)`, `contarPendientes`, `limpiarTodoLocal`.
- **Criterios:** pruebas con IndexedDB simulado. Si hace falta una dependencia que no esté instalada, detenerse (regla 8).
- **Verifica tú:** `cd frontend; npm run test:unit -- --run`

### T-F06 Sesión de repaso

- **Depende de:** T-F05, T-F04.
- **Crear:** `src/modulos/practica/{VistaRepaso.vue,sesion.ts}` y `src/modulos/practica/__tests__/sesion.spec.ts`.
- **Comportamiento:**
  1. Carga la cola local. Si está vacía, indica que hay que sincronizar.
  2. Muestra solo el enunciado. Permite indicar la confianza previa (1 a 5, opcional).
  3. El botón «Mostrar respuesta» está desactivado hasta que haya texto en el campo de respuesta o se marque «Lo respondí mentalmente».
  4. Tras mostrar la respuesta, cuatro botones: «Otra vez», «Difícil», «Bien», «Fácil». Con «Otra vez» se ofrece elegir el tipo de error.
  5. Guarda un intento local con `crypto.randomUUID()`, `momento` en UTC, `tiempo_ms` desde que se mostró el enunciado hasta calificar, `nivel_ayuda` 0 y el `id` de sesión de la visita. Pasa a la siguiente.
  6. Una actividad calificada «Otra vez» reaparece al final de la cola de esa sesión. El cliente nunca calcula intervalos definitivos.
- **Lógica pura en `sesion.ts`:** orden de la cola, regla de reaparición y resumen final, con pruebas.
- **Si `crypto.randomUUID` no existe:** detenerse y reportar.
- **Verifica tú:** pruebas y, a mano, completar una sesión de cinco actividades.

### T-F07 Sincronización

- **Depende de:** T-F06, T-B08.
- **Crear:** `src/sincronizacion/sincronizador.ts`, `src/sincronizacion/EstadoSync.vue`, pruebas con `fetch` simulado.
- **Modificar:** `src/stores/apuntes.ts` y `src/modulos/cuaderno/EditorApunte.vue` (para encolar ediciones en `apuntes_pendientes` cuando falle la red y permitir resolver los conflictos 409 detectados durante la sincronización).
- **Comportamiento:**
  - `enviarPendientes()` manda los intentos pendientes en lotes de hasta 100 a `/api/intentos/lote/`; marca como enviados los `aceptados` y los `duplicados`; conserva los `rechazados` con su motivo y los muestra; ante un error de red deja todo pendiente y reintenta con espera creciente.
  - `traerCola()` pide `/api/cola/?dias=2&limite_nuevas=10` y reemplaza la cola local, ejecutándose **solo después** de que `enviarPendientes()` termine sin intentos pendientes por enviar.
  - Envía también `apuntes_pendientes` con su `version_base`; un 409 los mueve a una lista de conflictos para resolver en el editor.
  - Se dispara al iniciar, al volver la conexión (`online`), al terminar una sesión de repaso y con un botón manual.
  - Una respuesta 403 detiene la sincronización, marca `autenticado = false`, redirige al inicio de sesión y conserva los pendientes.
  - `EstadoSync.vue` muestra pendientes, último sincronizado y total enviado, con región `aria-live`.
- **Criterios:** pruebas de lote parcialmente aceptado, error de red, reenvío idempotente y 403.
- **Verifica tú:** pruebas y, a mano, hacer repasos y comprobar en el servidor (`GET /api/cuenta/exportar/`) que el número de intentos coincide con el total enviado.

### T-F08 PWA y uso sin conexión

- **Depende de:** T-F07.
- **Modificar:** `vite.config.ts` (`vite-plugin-pwa` con precache del shell de la aplicación, `navigateFallbackDenylist: [/^\/api/]` y manifiesto con nombre, colores y rutas de íconos); `src/main.ts` si hace falta.
- **Reglas:** no se cachea `/api/*` en el service worker (los datos viven en IndexedDB). Los íconos los pone la persona en `public/icons/` antes de probar; la tarea solo los referencia.
- **Verifica tú:**

```powershell
cd frontend
npm run build
npm run preview
```

Abre la app, inicia sesión, sincroniza, activa el modo sin conexión en las herramientas del navegador, recarga y haz una sesión de repaso. Desactiva el modo sin conexión y comprueba que se sincroniza.

### T-F09 Métricas, exportación y borrado

- **Depende de:** T-F07, T-B09, T-B10.
- **Crear:** `src/modulos/metricas/VistaMetricas.vue`, `src/modulos/ajustes/VistaDatos.vue`, `src/stores/metricas.ts`.
- **Comportamiento:** tabla de retención diferida, tabla de calibración y lista de errores recurrentes; exportar descarga el JSON; borrar pide escribir «BORRAR TODO», limpia los datos en el servidor, ejecuta `limpiarTodoLocal()` en Dexie y muestra el resultado.
- **Verifica tú:** pruebas y, a mano, exportar, borrar en una cuenta de prueba y comprobar que todo queda vacío tanto en el servidor como en IndexedDB.

### T-F10 Estilos mínimos y accesibilidad (autoriza tocar estilos)

- **Depende de:** T-F09.
- **Autorizado:** crear y editar `src/estilos/base.css` y los estilos de los componentes de esta tarea.
- **Requisitos:** contraste de texto de al menos 4.5:1; foco visible en todos los controles; áreas de pulsación de al menos 24 por 24 píxeles CSS; respetar `prefers-color-scheme` y `prefers-reduced-motion`; etiquetas asociadas a todos los campos; sesión de repaso operable con teclado (teclas 1 a 4 para calificar); tamaño de texto ajustable desde ajustes.
- **Verifica tú:** recorrer repaso y sincronización solo con teclado y ejecutar la auditoría de accesibilidad de las herramientas del navegador. Corregir lo que reporte.

## 6. Criterios de salida de la Fase 1

1. Las pruebas de backend y frontend pasan; `ruff` y `npm run lint` sin errores.
2. Sin conexión: tras sincronizar, hacer diez repasos en modo sin conexión, volver a conectar y sincronizar; el total en el servidor coincide con el total local y no hay duplicados.
3. Cerrar la pestaña en mitad de una sesión no pierde intentos ni repite actividades ya respondidas con resultado $\ge 2$.
4. `reconstruir_estados` dos veces seguidas: la segunda escribe 0 cambios.
5. Exportar y borrar funcionan y dejan vacío tanto el servidor como el almacenamiento local.
6. Cuatro semanas de uso real en un tema, sin pérdida de eventos y con las métricas visibles. Lleva una bitácora de incidencias.

## 7. Después de la Fase 1

La Parte 2 se redacta con lo que enseñe el uso real. Antes de empezarla quedan por cerrar: la rúbrica de calidad de preguntas (laguna 4), la taxonomía del conocimiento (laguna 5), la verificación de licencias y versiones de ELK.js y Markmap, y la decisión sobre el proveedor de IA y su límite de gasto.
