# Recogida pública de voces — GitHub Pages + Supabase

## Protocolo 3 con las dos frases originales

La página pide nombre, primer apellido, edad, sexo, nacionalidad y acento. Inserta el nombre y el apellido en las dos frases. Se graba cada una dos veces. El formulario es público, sin invitaciones ni QR. Se mantienen los nombres descriptivos en Storage y en local, el consentimiento y los dos años de conservación.

Al primer intento de grabación se fija la fecha local del dispositivo. El servidor la incluye en cada nombre como `AAAA_MM_DD`, seguida de frase, toma y UUID. La fecha de recepción en el servidor se conserva por separado. El navegador no guarda ni reutiliza identificadores entre sesiones. Para mantener la compatibilidad con el receptor V3, cada sesión genera su propio `study_id` y envía `script=original`. El receptor conserva la compatibilidad con las versiones previas. Fechas diferentes distinguen días. Para vincular sesiones por persona hace falta revisar las correspondencias en privado.

Se mide nivel, duración, actividad y saturación tanto en el cliente como en el receptor. La confirmación requiere cuatro posiciones distintas.

### Instalación del protocolo 3 en un entorno anterior

1. Ejecutar `python scripts/build_dashboard.py`. Verificar archivos generados, tests de Python y de Node. La validación no publica. `tests/migrations.cjs` prueba las tres migraciones en PostgreSQL en memoria con tablas de Storage simuladas.
2. En un proyecto que ya tenga la versión pública 2 aplicar **solo** `supabase/migrations/202612160003_sessions.sql`. Ensayar antes de modificar el entorno real.
3. Desplegar `deployment/collect-voice/index.ts` en la función existente. Conservar los orígenes permitidos y mantener los secretos de administración en servidor.
4. Probar confirmación 1–4, interrupción y reintento antes de publicar Pages. Incluir `quality.mjs`. Un push a la rama de trabajo de voz no publica Pages. Verificar micrófono, descarga privada y un caso sintético de revisión.

### Banco privado y bajas

La próxima sincronización local utilizará el código de esta carpeta. No se ha modificado la programación. En `downloads/recogida` se conservan el manifiesto y los WAV. Las nuevas descargas de menores o sin edad van a `review/audio/`. Los WAV preexistentes no se mueven. En Storage se distinguen mediante metadatos y edad dentro del mismo bucket privado. El banco vuelve a comprobar la edad.

- `python scripts/session_bank.py downloads/recogida` revisa la copia sin red. Genera `bank.json` con sesiones aptas, motivos de revisión y número de WAV fuera del manifiesto. Excluye menores, datos incompletos, hashes duplicados, consentimiento ausente, retiradas y plazo vencido.
- Para relacionar sesiones crear dentro de esa carpeta privada un archivo `identities.json` de la forma `{"UUID-de-sesion":"P001","otro-UUID":"P001"}`. Asignar un código único por persona tras confirmar la identidad. Los nombres iguales no bastan para confirmar una identidad. Los casos sin confirmar solo se comparan dentro de su sesión.
- Guardar en `withdrawn.json` una lista JSON de UUID de sesiones retiradas, incluidas todas las relacionadas. El descargador omite esas sesiones y la evaluación las excluye incluso sin sincronizar. `expired.json` enumera tomas fuera de plazo en la última descarga. Ninguna exclusión borra por sí sola el contenido existente.
- Revisar `scripts/audit_sessions.sql` en el editor privado para localizar sesiones parciales, reservas pendientes, registros vencidos y objetos sin ficha. El reintento de la misma toma verifica el SHA del objeto.
- En retiradas o caducidad, verificar los objetos por sesión, eliminarlos mediante Storage y después retirar sus registros. Revisar Windows, OneDrive, Mac, manifiestos, historiales, QR, informes, carpetas de revisión, papelera y respaldos. Confirmar la ausencia tras sincronizar. La carpeta de trabajo está bajo OneDrive. Revisar los accesos y la sincronización. No publicar WAV, datos privados, secretos ni ficheros de correspondencia.

## Referencia histórica de la versión 2

Cualquier persona con el enlace puede rellenar sus datos y enviar cuatro grabaciones. No se piden invitaciones ni códigos, no se generan QR ni comparaciones. Las tablas y WAV son privados; solo el receptor alojado tiene acceso de escritura y la administración puede descargar.

### Despliegue histórico de V2
El usuario ha aplicado la migración pública y desplegado el receptor actualizado. Se ha comprobado que las peticiones sin invitación llegan a la validación de audio. Para reproducir el despliegue en otro entorno, aplicar estos dos pasos antes de publicar el frontend:

1. SQL Editor: ejecutar `supabase/migrations/202611160002_public_collection.sql`, después de la migración inicial ya ejecutada. Conserva las tablas y muestras previas. No volver a ejecutar la inicial.
2. Edge Functions → collect-voice → editor: reemplazar todo index.ts por `deployment/collect-voice/index.ts` y desplegar. Mantener Verify JWT desactivado y secreto ALLOWED_ORIGINS=https://manumartin3112.github.io.

El archivo único se genera con `python scripts/build_dashboard.py`. No editarlo a mano. Los originales están en supabase/functions/collect-voice/.

Después, subir la rama mejora/recogida-voces inicia el workflow de Pages. El workflow publica solamente index.html, app.js, config.js, recorder.js y .nojekyll. URL: https://manumartin3112.github.io/dataset-voz/. No es necesario fusionar main.

### Protocolo público 2
Recupera nombre, primer apellido, edad, sexo, nacionalidad y acento del formulario original; no solicita dispositivo ni condiciones (retirados a petición del usuario; metadatos internos indican No recogido/No recogidas). Conserva sus instrucciones y estas frases, cada una dos veces:

- Buenos días soy [Nombre y Primer apellido] y esto es una prueba de reconocimiento de voz.
- Buenos días soy [Nombre y Primer apellido] y esta grabación se utiliza para otra comprobación del sistema.

WAV PCM mono de 16 bits a la frecuencia del navegador (no remuestreado), de 3 a 30 segundos. El mínimo anterior de 8 segundos se reduce porque las frases originales pueden durar menos: no pedir texto improvisado ni silencio para rellenar. Esto no detecta silencio, clipping ni garantiza calidad biométrica; la evaluación posterior debe medirlos.

Se pueden escuchar y repetir tomas antes de enviar. Los datos se fijan al iniciar la primera grabación para no mezclar identidades. Al enviar se requiere consentimiento. Si se interrumpe, reintentar desde la misma página conserva UUID y no reenvía las tomas confirmadas. Una toma cuyo envío ya se ha intentado no se puede reemplazar, para evitar conflictos con confirmaciones perdidas. Recargar pierde las tomas locales no enviadas.

Cada sesión tiene un UUID automático; no se infiere que nombres iguales sean la misma persona. El campo participant en metadatos es la referencia de sesión, NO una identidad biométrica verificada. Para pruebas entre días/dispositivos hace falta revisar la correspondencia entre sesiones antes de construir pares genuinos/impostores.

## Archivos y privacidad
Ejemplo de nombre privado: Ana_Garcia_30_M_Espanola_Madrileno_2026_11_16_frase1_toma1_UUID.wav. Normaliza caracteres y limita longitud; conserva los datos originales completos en metadata. El UUID evita sobrescrituras por nombres iguales. Los nombres no se incluyen en el repo ni en una galería pública.

El aviso final describe finalidad, datos, retirada y dos años de conservación, con consentimiento explícito. No se localizó una copia literal del aviso antiguo en main; se conserva la información de privacidad disponible, sin afirmar equivalencia legal. Contacto con el organizador por el canal del enlace. El texto no programa la eliminación: aún falta automatizar/verificar el borrado de WAV y registros a los dos años y tramitar retiradas solicitadas.

## Controles del receptor
Valida cuerpo limitado a 8,1 MB, WAV de hasta 8 MB, metadatos y consentimiento. Sin claves de administración en el navegador. Solo servicio puede llamar reserve_public_voice_take; tablas con RLS y bucket privado. CORS permite la web configurada, pero NO es autenticación ni impide scripts externos.

Reserva serializada en BD: idempotencia por UUID + SHA256 + metadatos, cuatro combinaciones frase/toma únicas por sesión, datos de sesión coherentes y escritura sin sobrescribir. Solo confirma después de guardar el objeto y marcar complete. Los reintentos comprueban el contenido ya existente si se perdió la respuesta de subida.

voice_collection_settings permite pausar (enabled=false). Límites iniciales: 700.000.000 bytes reservados de nuevas tomas y 400 tomas/día; pendientes también cuentan. No son una protección completa contra bots: alguien podría agotar el cupo. No se afirma disponibilidad para tráfico masivo. No hay CAPTCHA ni identificación real del participante. Al agotarse la capacidad devuelve 429 y no confirma el envío. Las muestras anteriores tienen size_bytes=0 y deben contabilizarse aparte si existen.

## Descargar
Desde una terminal privada con Python, definir SUPABASE_URL=https://etyabuzgiposbhzpmadm.supabase.co y SUPABASE_SERVICE_ROLE_KEY con la clave legacy service_role del proyecto (nunca en Git, config.js ni mensajes de chat). Ejecutar:

```sh
python scripts/admin.py download downloads/recogida
```
Descarga WAV completos con sus nombres y manifest.json, verifica SHA256. Conserva compatibilidad con UUID.wav de la versión anterior. Una descarga no elimina archivos locales aunque se hayan retirado del servidor: gestionar también esas copias. El comando invite y tablas de invitaciones quedan solo por compatibilidad; no se usan en el flujo público. prototype_python/ es un prototipo histórico, no desplegarlo.

## Comprobaciones
```sh
node --test tests/*.test.mjs
node --check app.js
python scripts/build_dashboard.py
```
Las pruebas simulan HTTP/Storage y el DOM; no sustituyen ejecutar SQL, comprobar RLS y Storage reales ni probar micrófono en móvil/Mac. Antes de distribuir: una sesión real, confirmar cuatro filas complete, cuatro WAV privados y descarga íntegra; probar reintento y petición inválida. No mezclar muestras sintéticas de tests con las de evaluación.

## Descarga automática en este PC Windows
Preparada la automatización local de Codex «Descargar muestras de voz», los lunes a las 10:00 (Europe/Madrid). No se recuperan ejecuciones perdidas; el modo -Scheduled solo admite iniciar durante el minuto 10:00 del lunes. Activación inicial: abrir Activar-descargas.cmd e introducir una única vez la clave legacy service_role. Se comprueba acceso y se guarda como SecureString cifrado por DPAPI en %LOCALAPPDATA%/VoiceQRCollection/supabase-key.xml, fuera del repositorio y OneDrive; solo se descifra temporalmente para el proceso de descarga del mismo usuario de Windows. No copiar la clave a otro equipo ni publicarla. El usuario autorizó expresamente este almacenamiento administrativo el 16/11/2026.

Destino estable: downloads/recogida/audio y manifest.json. Conserva los archivos existentes y comprueba SHA256; paginación por ID, manifiesto reemplazado al completar. Nuevas inserciones concurrentes que queden antes del cursor se recuperan en una ejecución posterior. Mutex evita ejecuciones locales solapadas. Tres pruebas de descarga en tests/test_download.py verifican incrementalidad, corrupción y más de 500 registros.

La automatización necesita este equipo y el ejecutor local de Codex disponibles; no descarga con el PC apagado. No analiza automáticamente ni elimina datos (incluidas copias retiradas del servidor). Si falta la clave, devuelve PENDIENTE_CONFIGURACION y no intenta acceder. Para desactivarla, pausar «Descargar muestras de voz» en Codex; revocar la clave en Supabase invalida el acceso. Activación completada y sincronización no interactiva validada el 16/11/2026: cuatro tomas verificadas, cero nuevas. Pendiente observar el primer disparo semanal del programador.
