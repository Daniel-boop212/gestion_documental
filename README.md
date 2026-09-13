# Gestión Documental UMS

Aplicación local en Python para registrar documentos institucionales por servicio y tipo documental.

## Ejecutar

```powershell
python main.py
```

También puedes abrir `run.bat` desde Windows.

## Dependencias recomendadas

La app usa `customtkinter` para una apariencia más moderna, `tkcalendar` para seleccionar fechas, `reportlab` para exportar actas en PDF y `openpyxl` para exportar Excel. Instala las dependencias con:

```powershell
python -m pip install -r requirements.txt
```

También puedes abrir `install_deps.bat`.

## Acceso inicial

Las claves están en `ums_documental/security.py` para que luego puedas cambiarlas fácil sin tocar la interfaz.

- Administrador: `admin123`
- Servicios: código del servicio en minúscula + `123`. Ejemplo: ortopedia `OR` entra con `or123`.
- Clave maestra para consultar/modificar contraseñas desde Datos: `Daniel2024.`

El administrador entra sin seleccionar servicio porque puede ver y editar todo. Los servicios sí seleccionan su servicio al iniciar sesión y solo ven sus propios documentos.

## Almacenamiento

La aplicación no usa base de datos. Guarda los datos en:

- `data/documents.json`: metadatos de documentos.
- `data/settings.json`: consecutivo global.
- `data/pdfs/`: archivos PDF cargados.
- `data/images/`: firmas cargadas para actas.
- `data/actas/`: PDFs generados de actas.
- `data/passwords.json`: contraseñas internas de administrador y servicios.

Los PDF de actas usan los datos institucionales guardados en `data/settings.json`. Por defecto el nombre es `Clinica` y el logo esperado es:

```text
data/images/logo_clinica.png
```

Puedes poner ahí una imagen PNG con ese nombre antes de ejecutar la app, o cambiar el nombre y logo desde la pestaña `Datos` en la sección `Datos institucionales`. Cuando eliges un logo desde la app, se copia a `data/images/` para que no dependa de la ruta original del usuario.

El consecutivo es global para toda la institución. Por ejemplo, si existe `UMS-OR-PL-001`, el siguiente documento será `002` aunque sea de otro servicio o tipo.

Las actas de aprobación y socialización se diligencian desde sus pestañas dentro del detalle de cada documento. Al seleccionar una firma o exportar un acta, la aplicación copia los archivos a sus carpetas internas para no depender de rutas externas del usuario.

## Vistas principales

- `Gestión documental`: listado, filtros, creación, edición, PDF original y actas por documento.
- `Dashboard`: indicadores, avisos de próxima actualización y gráficas filtrables por uno o varios servicios.
- `Datos`: exportación/importación de la carpeta `data` como ZIP, exportación Excel filtrable por servicio y administración de contraseñas. Esta vista es solo para administrador.

## Organización del código

La interfaz quedó separada por vistas para que las próximas mejoras no obliguen a tocar un archivo gigante:

- `ums_documental/ui.py`: ventana principal, sesión y navegación lateral.
- `ums_documental/login_view.py`: inicio de sesión.
- `ums_documental/documents_view.py`: tabla, filtros y pestañas del documento.
- `ums_documental/document_form.py`: creación y edición de documentos.
- `ums_documental/acta_view.py`: actas de aprobación y socialización.
- `ums_documental/dashboard_view.py`: indicadores y gráficas.
- `ums_documental/data_view.py`: importación/exportación de datos.
- `ums_documental/security.py`: verificación interna de contraseñas.
