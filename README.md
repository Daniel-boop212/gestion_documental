# Gestión Documental UMS

Aplicación local en Python para registrar documentos institucionales por servicio y tipo documental.

## Ejecutar

```powershell
python main.py
```

También puedes abrir `run.bat` desde Windows.

## Dependencias recomendadas

La app usa `PyQt6` como interfaz de escritorio, `reportlab` para exportar actas en PDF y `openpyxl` para exportar Excel. Instala las dependencias con:

```powershell
python -m pip install -r requirements.txt
```

También puedes abrir `install_deps.bat`.

## Acceso

Las claves están en `ums_documental/security.py` para que luego puedas cambiarlas fácil sin tocar la interfaz.

- Administrador inicial: `admin123`.

Las personas ingresan con un usuario y contraseña que crea el administrador en `Datos > Usuarios y servicios`. Cada usuario pertenece a un servicio y ve los mismos documentos de ese servicio. Las contraseñas personales requieren al menos 8 caracteres, una letra y un número.

## Almacenamiento

La aplicación no usa base de datos. Guarda los datos en:

- `data/documents.json`: metadatos de documentos.
- `data/settings.json`: consecutivo global.
- `data/pdfs/`: archivos PDF de los documentos.
- `data/words/`: documentos Word heredados, conservados para no perder archivos previos.
- `data/images/`: firmas cargadas para actas.
- `data/actas/`: PDFs generados de actas.
- `data/passwords.json`: contraseña de administrador y credenciales heredadas de servicios.
- `data/users.json`: usuarios personales y contraseñas protegidas con PBKDF2.
- `data/services.json`: servicios configurados.
- `data/readings.json`: respuestas de lectura por persona, documento y fecha.

Al iniciar, la app reserva un bloqueo exclusivo en la carpeta compartida y muestra el equipo y la cuenta de Windows que ya la está usando. Solo se permite una instancia activa a la vez. Esto evita que dos instancias escriban simultáneamente sobre los mismos archivos JSON; por lo mismo, las personas deben turnarse para usar la app. El bloqueo requiere una carpeta compartida en vivo que respete bloqueos de archivos (por ejemplo, un recurso compartido SMB); una carpeta replicada por OneDrive o similar no garantiza exclusión entre equipos.

Los PDF de actas usan los datos institucionales guardados en `data/settings.json`. Por defecto el nombre es `Clinica` y el logo esperado es:

```text
data/images/logo_clinica.png
```

Puedes poner ahí una imagen PNG con ese nombre antes de ejecutar la app, o cambiar el nombre y logo desde la pestaña `Datos` en la sección `Datos institucionales`. Cuando eliges un logo desde la app, se copia a `data/images/` para que no dependa de la ruta original del usuario.

El consecutivo es global para toda la institución. Por ejemplo, si existe `UMS-OR-PL-001`, el siguiente documento será `002` aunque sea de otro servicio o tipo.

Las actas de aprobación se diligencian desde el detalle del documento. La socialización se registra cuando cada persona abre el PDF en el visor integrado y responde al cerrar si lo leyó; si responde que no, debe dejar el motivo. El administrador consulta el historial en `Datos`.

## Vistas principales

- `Dashboard`: indicadores, avisos de próxima actualización y gráficas filtrables por uno o varios servicios. El administrador también ve el resumen de aceptación, rechazo y pendientes.
- `Registro de lectura`: historial filtrable de respuestas y detalle de cada registro. Solo para administrador.
- `Gestión documental`: listado, filtros, carga de PDF, acta de aprobación y fichas de documentos con acciones para abrir sus PDF. El administrador puede asignar lectores individuales además del servicio propietario.
- `Datos`: exportación/importación de `data`, exportación Excel, administración de usuarios y servicios, y contraseñas. Esta vista es solo para administrador.

## Organización del código

La interfaz PyQt6 quedó separada por responsabilidades, tomando como referencia organizativa el proyecto Gestión Clínica, pero sin compartir sus archivos:

- `ums_documental/app_window.py`: ventana principal, sesión y navegación lateral.
- `ums_documental/ui/`: estilos, diálogos, campos de fecha, gráficas y controles reutilizables.
- `ums_documental/views/`: inicio de sesión, documentos, actas, dashboard y datos.
- `ums_documental/forms/`: diálogos de creación y edición.
- `ums_documental/storage.py`: almacenamiento local, archivos y exportaciones.
- `ums_documental/security.py`: verificación interna de contraseñas.
