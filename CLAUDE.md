# Éfika Ingeniería – informes de clientes fotovoltaicos

## Resumen de factura para el cliente (modelo oficial)

Cuando pidan "el reporte", "el informe" o "el resumen" de un cliente **para entregárselo**, sobre todo si
envían la factura de la distribuidora (Edenorte, Edesur, Edeeste), usa este formato. Es el modelo aprobado
desde noviembre 2026: `informes/dany_brito_casa/Resumen_Factura_Casa_Dany_Brito_Nov_2026.pdf`.

- Una sola página, lenguaje sencillo para un cliente no técnico, con el logo de Éfika arriba,
  el rayo como marca de agua y el recuadro azul final con el rayo amarillo.
- Lo generado (y lo enviado a la distribuidora) va en **verde**; lo consumido (y lo tomado de la
  distribuidora) va en **rojo**. En el segundo cuadro, "enviado" queda debajo de "producido" y
  "tomado" debajo de "consumo".
- Termina diciendo que el sistema está funcionando bien.
- **No** incluir recomendaciones de limpieza (Éfika hace ese mantenimiento), ni "use los equipos de día",
  ni "está usando más energía de la que producen los paneles", ni "envíenos una foto de la factura".
  La única nota es la comparación de consumo con el mismo mes del año anterior.

### Pasos

1. Leer la factura (PDF): contrato, período de facturación (fechas de lectura), tarifa, kWh facturados,
   cargo fijo, energía, cargo uso de red medición neta, total, e **histórico de consumos** (13 meses).
2. Datos del sistema para ese mismo período (ambas fechas incluidas):
   ```bash
   cd programa && python resumen_factura.py datos --planta "<fragmento del nombre>" --desde AAAA-MM-DD --hasta AAAA-MM-DD
   ```
   Da `gen`, `cons`, `red` (tomado de la red) e `iny` (enviado a la red). Solo Deye por ahora.
3. Crear `informes/<slug>/resumen.json` copiando `informes/dany_brito_casa/resumen.json`:
   - `historico`: los 13 meses de la factura (`facturado`); marcar el mes de la instalación con
     `"instalacion": true`; en los meses con paneles agregar `"real"` = consumo real medido por el sistema
     en ese período (si el usuario da el dato, usar el suyo).
   - `tarifa` debe existir en `programa/config.ini` (BTS-1 y BTS-2 de Edenorte están cargadas).
   - Opcional: `notas` (lista) reemplaza la nota automática; `conclusion` reemplaza el texto final;
     `factura.otros` = `[["concepto", monto], ...]` para cargos adicionales.
4. Generar y revisar la imagen (debe quedar en 1 página):
   ```bash
   cd programa && python resumen_factura.py pdf ../informes/<slug>
   ```
5. Commit + push del PDF y `resumen.json`, y enviar el PDF al usuario.

## Tarifas de las EDEs

Se usan las "tarifas de transición a aplicar" de la SIE (en `programa/config.ini`). Por tramos:
los primeros 200 kWh a un precio, de 201 a 300 a otro, de 301 a 700 a otro; **si el consumo pasa de
700 kWh, todos los kWh se cobran al precio de ">700"**. El cargo por uso de red de medición neta es
RD$4.20 por kWh enviado a la red.

## Informe técnico de generación vs consumo

El informe largo (varias páginas, análisis mensual) lo produce la skill `informe-generacion-consumo`
(ejemplos en `informes/luis_lopez/`, `informes/jimenez_olivares/`).
