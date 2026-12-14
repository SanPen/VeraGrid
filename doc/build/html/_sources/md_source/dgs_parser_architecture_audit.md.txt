# Auditoría de arquitectura del importador DGS

Esta auditoría revisa la apertura de una red DGS desde `FileOpen`, la construcción de equipos y la importación dinámica RMS y EMT. El [flujo de ejecución DGS](dgs_parser_execution_flow.md) complementa esta revisión con el detalle de las llamadas. Las conclusiones proceden de leer el código del árbol de trabajo.

La mejora más rentable es **establecer una sola ruta de preparación RMS y dar a una sola operación la responsabilidad de instalar cada modelo en su equipo**. Después conviene mover el enlace de referencias a un punto en el que ya se conozcan las instancias definitivas. Los constructores de equipos, el materializador común de medidores y las representaciones `DgsCircuit` y `Block` ya aportan las piezas necesarias.

## Cómo se distribuye el trabajo hoy

| Etapa | Responsable en la ruta de apertura | Resultado |
## 2. Recorrido real al abrir un archivo

La entrada usada por `FileOpen` es [`dgs_to_veragrid.dgs_to_circuit`](../../src/VeraGridEngine/IO/dgs/dgs_to_veragrid.py). El paquete también la exporta desde `dgs/__init__.py`. La función homónima de `dgs_parser.py` pertenece a otra implementación antigua y no es esta ruta.

```text
flowchart TD
    A[FileOpen o llamada directa] --> B[dgs_to_veragrid.dgs_to_circuit]
    B --> C[DgsCircuit.parse_dgs]
    C --> D[Registros DGS tipados]
    D --> E[Conversión de red estática]
    E --> F[MultiCircuit con dispositivos]
    F --> G{Información dinámica solicitada}
    G -->|No| R[Devolver circuito]
    G -->|Sí| H[DynDgsParser y DynamicModelImport]
    H --> I[Definiciones DSL y mapa de conexiones]
    I --> J[Bloques de control]
    J --> P[Medidores RMS si procede y ensamblaje físico]
    P --> K[Registro y asignación de plantillas]
    K --> L[Preparación RMS y finalización de particiones]
    L --> M[Conexión de fuentes existentes e instancias compartidas]
    M --> N[Referencias de frecuencia, actuadores, eventos y diagnósticos]
    N --> R
```

El orden concreto de la ruta dinámica es importante:

1. `DgsCircuit.parse_dgs` lee el archivo una vez para la ruta principal.
2. `dgs_to_circuit` convierte la red estática: bases, buses, catálogos, líneas, transformadores, cargas, máquinas, convertidores y asociaciones físicas.
3. Se crea `DynDgsParser`, que conserva ese mismo origen y circuito de destino y crea un `DynamicModelImport`.
4. `classify_static_dev_and_build_missing_models` clasifica FID por familias. Su nombre promete más de lo que hace su cuerpo actual: principalmente prepara conjuntos de identificación.
5. `prepare_dgs_logical_actuator_topology` resuelve topología de actuadores antes de construir sus modelos definitivos.
6. `DynamicModelImport.convert_and_add_templates` construye y registra modelos por raíz DGS; contempla raíces con un equipo y raíces repartidas entre varios equipos. En RMS identifica y materializa los medidores nativos dentro de esta construcción, antes de instalar las plantillas. El ensamblaje de los equipos nativos incorpora esos controles y medidores.
7. `apply_templates_to_devices` instala las plantillas en sus hosts físicos exactos, construye las máquinas nativas sin controlador cuando corresponde y llama a `connect_measurement_sources()` para conectar los extremos físicos ya disponibles.
8. `DynDgsParser.prepare_dgs_circuit_for_rms` completa los modelos RMS que faltan y prepara buses y capacitancias. Esta llamada aparece en la ruta dinámica; la construcción nativa y la instalación de eventos sí contienen decisiones explícitas de dominio RMS/EMT.
9. `finalize_partitioned_roots` conecta las particiones ya instanciadas y las fuentes de sus mediciones, reconstruye diccionarios afectados por propagación de UID y actualiza diagramas y plantillas. No vuelve a identificar ni a construir los medidores. Si no se consigue completar una raíz particionada, la entrada principal vuelve a ejecutar la preparación RMS para cubrir los modelos que hayan quedado vacíos.
10. Se instalan los controladores integrados de shunts cuando el destino es RMS. Si se solicitaron modelos completos de inyección, se envuelven las plantillas correspondientes y se actualizan los índices de conversión.
11. `complete_model_references` llama, en este orden, a `connect_measurement_sources()`, `bind_dgs_shared_instances()` y `_bind_dgs_elmsym_reference_frequencies()`. Conecta variables ya existentes sobre las instancias definitivas; no construye otra capa de mediciones.
12. Se enlazan los actuadores lógicos y los eventos de interruptores; los eventos RMS se construyen después sobre las variables finales.
13. `report_inputs_without_source` emite los diagnósticos finales de entradas sin fuente y entradas de interfaz también producidas dentro del modelo.
14. Hay una comprobación final específica de asignación de máquinas asíncronas soportadas antes de devolver el circuito.

La construcción de medidores nativos y la conexión de sus fuentes son operaciones distintas. La primera ocurre durante la construcción de las plantillas; la segunda puede repetirse cuando aparecen o cambian instancias físicas. También siguen existiendo conexiones antes y después de duplicar y una segunda preparación RMS condicionada al resultado de la finalización de particiones.

## 3. Mapa completo de archivos y responsabilidades

Todas las rutas de esta tabla son relativas a `src/VeraGridEngine/IO/dgs`.

### 3.1 Lectura, datos y entradas públicas

| Archivo | Responsabilidad actual | Observación |
|---|---|---|
| `__init__.py` | Exporta la entrada de importación y operaciones de extracción de bloques. | Importa de forma inmediata conversores de nivel alto; importar el paquete no equivale a cargar solo sus registros. |
| `dgs_objects.py` | Esquemas de campos, clases de registros, conversión de valores, lectura de vectores y matrices y serialización de filas. | Su tamaño responde en parte al número de clases del formato. No debe juzgarse igual que un orquestador de tamaño equivalente. |
| `dgs_circuit.py` | Lee cabeceras y filas, agrupa registros por clase, conserva eventos, escribe DGS y proporciona índices y acceso al mapa de conexiones. | Mezcla contenedor de origen y lectura/escritura, pero mantiene fuera la construcción de equipos VeraGrid. |
| `dgs_parser.py` | Parser antiguo basado en tablas y conversión a circuito. | No es la entrada de `FileOpen`; no se encontraron importadores de esta implementación en el código revisado. |
| `veragrid_to_dgs.py` | Convierte dispositivos VeraGrid en registros DGS y coordina la exportación. | Es el camino inverso; no debe confundirse con una fase de importación. |

### 3.2 Lenguaje, gráficos y conexiones simbólicas

| Archivo | Responsabilidad actual | Observación |
|---|---|---|
| `dgs_graphical_interfaces.py` | Interpreta clases de conectores, ordinales de puertos y contratos de operadores gráficos. | Traduce convenciones del formato sin construir el circuito eléctrico. |
| `dgs_graphical_routing.py` | Resuelve pertenencia a ámbitos, nodos seleccionados y rutas mediante `BlkFrom`/`BlkGoto` y referencias gráficas. | Se ocupa del alcance de una conexión, no del valor físico de una señal. |
| `dgs_dynamic_connections.py` | Construye el mapa de declaraciones, conexiones, grupos de identidad, productores, alias y diagnósticos por ocurrencia. | Es la separación más clara entre inspección del origen y ejecución simbólica: no construye los `Block` finales. |
| `dgs_variable_bindings.py` | Registra qué `Var` implementa cada declaración; aplica conexiones mediante `VarFactory`, sustituye referencias y reconstruye diccionarios cuyas claves han cambiado de UID. | Hace más que almacenar correspondencias: también participa en decisiones sobre entradas conectadas y retenidas. |
| `dgs_to_blocks.py` | Interpreta DSL, crea expresiones simbólicas, materializa macros y operadores, organiza condiciones iniciales, construye bloques, subgrafos, catálogos y diagramas de bloques. | Acumula varias fases que podrían tener fronteras internas más explícitas. |
| `dgs_cartesian_rotation.py` | Simplifica transformaciones privadas entre coordenadas cartesianas y polares dentro de un modelo construido. | Es una transformación del modelo simbólico, no lectura de texto. |
| `dgs_lookup_arrays.py` | Construye expresiones de interpolación para tablas de consulta. | Responsabilidad pequeña y delimitada. |

### 3.3 Conversión y coordinación

| Archivo | Responsabilidad actual | Observación |
|---|---|---|
| Leer el archivo | `FileOpen` llama a `dgs_to_circuit`, que usa `DgsCircuit.parse_dgs`. | Un grafo de registros DGS con FID, datos de equipos, definiciones y declaraciones de eventos. |
| Construir la red física | `dgs_to_veragrid.py` resuelve terminales y crea buses, ramas e inyecciones en `MultiCircuit`. | Equipos físicos e identidades de origen utilizables durante el ensamblaje dinámico. |
| Preparar el contexto dinámico | `DynDgsParser` clasifica fuentes y prepara la topología de actuadores lógicos. | Clasificación por origen y ramas físicas disponibles para los actuadores. |
| Construir y registrar plantillas importadas | `DynamicModelImport.convert_and_add_templates` selecciona raíces, llama al intérprete DSL y a los constructores nativos, y registra plantillas de un equipo o de varias particiones. | Árboles `Block` con variables y ecuaciones. El resultado temporal conserva asociaciones por FID y slot. Un `BlkRef` aislado puede quedar como plantilla de catálogo. |
| Instalar y completar modelos | `apply_templates_to_devices` instala los modelos importados. La preparación RMS completa modelos ausentes y la finalización de particiones puede requerir una segunda preparación. | Instancias propiedad de los dispositivos. El setter de la plantilla materializa una copia para cada equipo. |
| Resolver referencias y aplicar comportamiento | El importador y `DynDgsParser` conectan mediciones, instancias compartidas, referencias de frecuencia y actuadores. Se importan eventos RMS y se informan entradas sin fuente. | Modelos con conexiones físicas y comportamiento de ejecución. |

[Entrada pública](../../src/VeraGridEngine/IO/file_open.py#L799) · [Lectura](../../src/VeraGridEngine/IO/dgs/dgs_circuit.py#L607) · [Orden de la fase dinámica](../../src/VeraGridEngine/IO/dgs/dgs_to_veragrid.py#L9494) · [Conversión y registro](../../src/VeraGridEngine/IO/dgs/dynamic_models/dynamic_model_import.py#L3020) · [Instalación](../../src/VeraGridEngine/IO/dgs/dynamic_models/dynamic_model_import.py#L3596) · [Instanciación RMS](../../src/VeraGridEngine/Devices/Parents/dynamic_parent.py#L370)

La apertura comparte la clase `DgsCircuit` de `dgs_circuit.py` entre conversión estática y dinámica. La duplicación con `dyn_dgs_parser.py` que figuraba en la auditoría anterior ya está eliminada. Sigue existiendo un camino histórico en `dgs_parser.py`; la entrada pública del paquete y `FileOpen` apuntan a `dgs_to_veragrid.py`. Antes de retirar la ruta histórica habría que comprobar también los consumidores externos. [Representación DGS](../../src/VeraGridEngine/IO/dgs/dgs_circuit.py#L176) · [Entrada pública del paquete](../../src/VeraGridEngine/IO/dgs/__init__.py#L5) · [Ruta histórica](../../src/VeraGridEngine/IO/dgs/dgs_parser.py#L1256)

## Problemas y cambios propuestos

### 1. Unificar la preparación RMS y definir qué ocurre cuando falla un modelo

La apertura llama a `DynDgsParser.prepare_dgs_circuit_for_rms`. En paralelo, `dgs_rms_preparation.py` expone otra preparación con su propio recorrido y su propio reporte. Comparten la selección de algunas plantillas, pero el método del parser resuelve `ElmLod` y `ElmGenstat` antes de invocar el selector común. También existen implementaciones paralelas del enlace de eventos de interruptor y de la preparación de topología de actuadores. Una prueba sobre una función libre puede pasar aunque el mismo caso recorra lógica distinta al abrir el archivo. [Preparación en la apertura](../../src/VeraGridEngine/IO/dgs/dyn_dgs_parser.py#L912) · [Preparación independiente](../../src/VeraGridEngine/IO/dgs/dgs_rms_preparation.py#L1518) · [Topología independiente](../../src/VeraGridEngine/IO/dgs/dgs_logical_actuator_binding.py#L274) · [Prueba que ejercita ambos caminos](../../src/tests/FileFormats/PowerFactory/test_dgs_svs_control_node.py#L74)

**Propuesta.** Hacer que el coordinador delegue en un solo servicio RMS. Antes de sustituir los recorridos, comparar las diferencias de selección, preparación de buses, metadatos, registro e informe. La entrada independiente puede delegar al mismo servicio conservando su contrato. Aplicar después el mismo criterio a los actuadores y al enlace de interruptores.

El resultado de preparación debería distinguir un equipo con modelo instalado, uno que espera la resolución de su compuesto, uno que admite un respaldo y uno que no puede simularse. Hoy, por ejemplo, un `ElmSvs` en servicio referenciado por un compuesto activo puede quedar sin modelo si el compuesto no se instala. El código de preparación devuelve `None` y el DAE registra un error cuando encuentra una inyección activa sin modelo. Recomiendo conservar el respaldo de susceptancia fija solo cuando se acepte explícitamente esa pérdida de comportamiento y se informe en el diagnóstico. Para los equipos sin respaldo físico sustentado, declarar el fallo antes de simular y preservar el estado de servicio del origen como evidencia. [Selección de respaldo para ElmSvs](../../src/VeraGridEngine/IO/dgs/dgs_rms_preparation.py#L935) · [Detección durante la inicialización RMS](../../src/VeraGridEngine/Simulations/Rms/problems/rms_problem_dae.py#L931)

### 2. Hacer explícita la relación entre origen y equipo físico

La construcción estática de `ElmAsm` y `ElmSvs` ya quedó separada de la creación de sus plantillas RMS autónomas. Quedan dos decisiones relevantes en la frontera. La conversión física de `ElmGenstat` puede agregar unidades paralelas cuando se activa la dinámica y existe un compuesto común. Además, el índice RMS de equipos autónomos quita `#` y la conversión física usa una función que extrae el último segmento de referencias con barra inversa. Las dos reglas pueden producir claves distintas, incluso antes de resolver los sufijos de unidades paralelas. [Construcción de ElmAsm](../../src/VeraGridEngine/IO/dgs/dgs_to_veragrid.py#L5808) · [Agregación de ElmGenstat](../../src/VeraGridEngine/IO/dgs/dgs_to_veragrid.py#L6977) · [Normalización estática](../../src/VeraGridEngine/IO/dgs/dgs_to_veragrid.py#L171) · [Índice RMS](../../src/VeraGridEngine/IO/dgs/dgs_rms_preparation.py#L826)

**Propuesta.** Compartir la resolución de referencias y registrar, al crear los equipos, la correspondencia entre el FID de origen y los equipos resultantes. Esa correspondencia debe conservar colisiones y expansiones, y permitir identificar un equipo concreto por tipo e identidad. Así, el importador dinámico puede consumir la decisión de conversión física sin volver a deducirla del `idtag`.

Para `ElmGenstat`, haría explícita la política de representación de unidades en paralelo con independencia de la opción de cargar ecuaciones. Antes de cambiar el valor por defecto, comprobar que el controlador común puede mantener un único propietario de sus estados y que se conservan las potencias, límites y bases. Si para una familia la física requiere un agregado, la decisión debe quedar en la conversión física y estar disponible también para la apertura estática.

### 3. Resolver el equipo una vez e instalar su modelo definitivo

`convert_and_add_templates` selecciona raíces y construye plantillas. `apply_templates_to_devices` vuelve a recorrer raíces y resolver equipos en la ruta de un solo propietario. Para inyecciones completas, `dgs_to_circuit` puede sustituir una plantilla ya asignada y actualizar a mano las asociaciones del resultado. La finalización de particiones también puede retirar instalaciones fallidas y provocar una segunda preparación general. Cada sustitución obliga a revisar qué referencias apuntan a la plantilla y cuáles a la instancia previa. [Conversión](../../src/VeraGridEngine/IO/dgs/dynamic_models/dynamic_model_import.py#L3020) · [Asignación](../../src/VeraGridEngine/IO/dgs/dynamic_models/dynamic_model_import.py#L3596) · [Finalización de particiones](../../src/VeraGridEngine/IO/dgs/dynamic_models/dynamic_model_import.py#L3432) · [Sustitución para inyecciones completas](../../src/VeraGridEngine/IO/dgs/dgs_to_veragrid.py#L9550)

**Propuesta.** Reutilizar el resultado de conversión para conservar, por raíz, los equipos seleccionados, la plantilla candidata y el resultado de instalación. Preparar las dependencias de red necesarias y componer la plantilla final antes de asignarla cuando sea posible. Centralizar en la instalación el registro de la instancia y la correspondencia de bloques y variables entre plantilla e instancia. En una raíz particionada, completar la instalación de todos sus equipos o devolver el conjunto afectado a la preparación para que aplique su política de respaldo.

El orden exacto de composición y conexión debe conservar las dependencias de buses, actuadores y particiones. La primera mejora puede consistir en hacer explícita la correspondencia con la instancia definitiva y acotar el reintento a los equipos afectados. Eso permite retirar después las sustituciones en el coordinador con pruebas que cubran el orden real de inicialización.

### 4. Dar al enlace final una responsabilidad distinta de la construcción de ecuaciones

La ruta RMS ya comparte el materializador de medidores nativos entre raíces de uno y varios equipos. El enlace de sus fuentes se invoca desde la asignación, la finalización de particiones y `complete_model_references`. A su vez, las particiones traducen variables, reindexan diccionarios que usan `Var` como clave y generan diagramas. El código debe conservar las identidades correctas aun cuando dos unidades se instalen en distinto orden o un extremo físico esté disponible tarde. [Materialización de medidores](../../src/VeraGridEngine/IO/dgs/dynamic_models/dynamic_model_import.py#L2115) · [Enlace de fuentes](../../src/VeraGridEngine/IO/dgs/dynamic_models/dynamic_model_import.py#L1888) · [Referencias finales](../../src/VeraGridEngine/IO/dgs/dyn_dgs_parser.py#L1145) · [Particiones](../../src/VeraGridEngine/IO/dgs/dynamic_models/dgs_model_partition.py)

**Propuesta.** Mantener la construcción única de medidores y hacer explícito, en las referencias pendientes que ya conserva el importador, qué extremos están disponibles y cuáles se han enlazado. Un único responsable de enlaces debe decidir cuándo conectar extremos y actualizar los consumidores de las identidades modificadas. Puede resolver conexiones antes del final si una operación posterior las necesita, pero la finalización debe saber cuáles siguen pendientes. Los diagramas pueden usar las conexiones resueltas como entrada. Las declaraciones de eventos se interpretan durante la importación; sus destinos ejecutables se resuelven cuando las instancias y sus variables están estabilizadas. [Importación de eventos](../../src/VeraGridEngine/IO/dgs/dgs_event_import.py#L389)

### 5. Separar las decisiones del lenguaje DSL de las decisiones de red

`dgs_to_blocks.py` interpreta definiciones, resuelve ocurrencias y materializa bloques, pero también contiene políticas de inicialización e interfaces con catálogos y ensamblaje. Además, el montaje de equipos nativos reconcilia al final variables algebraicas y parámetros retenidos. Por su parte, el informe de entradas sin fuente acepta como productores los UID declarados en ciertas colecciones de variables. Ese informe detecta entradas aparentemente huérfanas; un UID declarado como salida todavía puede carecer de una ecuación que lo determine. [Interpretación de definiciones](../../src/VeraGridEngine/IO/dgs/dgs_to_blocks.py#L3598) · [Construcción de ocurrencias](../../src/VeraGridEngine/IO/dgs/dgs_to_blocks.py#L5284) · [Reconciliación de almacenamiento](../../src/VeraGridEngine/IO/dgs/dynamic_models/dgs_native_model_workflow.py#L42) · [Diagnóstico de entradas](../../src/VeraGridEngine/IO/dgs/dynamic_models/dynamic_model_import.py#L3790)

**Propuesta.** Mantener una frontera entre definición interpretada, ocurrencia ensamblada y equipo conectado. El intérprete determina qué significa la definición. El ensamblador determina quién produce o retiene cada señal en esa ocurrencia. Los constructores nativos aportan sus ecuaciones e interfaces con el mismo contrato que utilizan los bloques de control. El enlace físico usa las identidades resultantes. Primero fijaría estos límites dentro de los módulos existentes y extraería funciones a otros archivos cuando sus dependencias ya estén claras.

Conviene distinguir tres verificaciones. El importador puede comprobar qué referencias se resolvieron, el ensamblador puede verificar la propiedad de las señales y una prueba de inicialización puede comprobar que el sistema resultante alcanza el equilibrio. Un diagnóstico limpio de referencias pendientes cubre solo la primera de esas condiciones.

## Reparto propuesto

| Responsable | Qué decide | Qué entrega a la fase siguiente |
|---|---|---|
| Lector DGS | Cómo interpretar tablas, tipos y referencias del archivo. | Un `DgsCircuit` que conserva la diferencia entre dato ausente y valor explícito. |
| Conversor físico | Qué dispositivos y terminales representan las filas DGS y cómo tratar unidades en paralelo. | `MultiCircuit` físico y correspondencia de origen a equipos. |
| Interpretación y ensamblaje | Qué ecuaciones representan los DSL y equipos nativos, y qué bloques poseen cada señal. | Plantillas candidatas y referencias externas identificadas. |
| Preparación RMS o EMT e instalación | Qué modelos requiere el dominio, cuándo instalar un modelo nativo y cuándo usar un respaldo. | Modelos instalados, correspondencia de variables y resultado por equipo o compuesto. |
| Enlace final | Qué salida o terminal definitivo abastece cada referencia pendiente. | Instancias conectadas y diagnóstico de referencias pendientes. |
| Eventos y presentación | Dónde actúa un evento y cómo representar el grafo construido. | Eventos, lógica asociada y diagramas que usan la identidad final. |
| Coordinación de apertura | En qué orden llamar a las operaciones y cómo devolver una importación parcial. | El circuito, con un diagnóstico que explique qué pudo importarse. |

El catálogo puede reutilizar la interpretación y el ensamblaje para producir plantillas inspeccionables. Conviene mantener una entrada de catálogo diferenciada de la apertura de una red, ya que sus plantillas pueden carecer de un equipo asignado. Las plantillas genéricas, `Block`, `VarFactory` y el solver siguen proporcionando los contratos comunes que el importador consume.

## Orden de implementación y criterios de aceptación

| Orden | Cambio | Cómo comprobarlo |
|---|---|---|
| 1 | Unificar las rutas de preparación RMS a partir de la que usa la apertura. Definir respaldo y fallo por equipo antes de consolidar el manejo de actuadores. | Abrir el mismo DGS por `FileOpen` y por la API del importador. Verificar modelos, estado de servicio, diagnósticos y repetición de la preparación sin reinstalar modelos válidos. Cubrir el SVC cuyo compuesto falla y la asíncrona con datos insuficientes. |
| 2 | Alinear la identidad de origen y hacer explícita la política de equipos paralelos. | Probar FID con prefijo o ruta y máquinas paralelas. Comparar equipos, potencias, bases y control común entre importación estática y dinámica. |
| 3 | Centralizar la instalación y estabilizar los enlaces, empezando por una raíz y luego por particiones. | Probar orden de instalación invertido, fallo parcial, inyección completa, medición remota, DSL compartido y persistencia. Comprobar que eventos y parámetros inicializables apuntan a las instancias que usa el solver. |
| 4 | Consolidar las reglas de propiedad de señales y reducir las responsabilidades del módulo DSL. | Probar macros anidadas, dos ocurrencias de una misma definición, alias, entradas retenidas y referencias sin productor. Ejecutar inicialización y una perturbación para comprobar el comportamiento de los modelos ensamblados. |

Los casos de [asíncronas](../../src/tests/FileFormats/PowerFactory/test_dgs_asynchronous_native_trajectories.py), [SVC](../../src/tests/FileFormats/PowerFactory/test_dgs_svs_control_node.py), [particiones](../../src/tests/FileFormats/PowerFactory/test_dgs_model_partition.py), [mediciones](../../src/tests/FileFormats/PowerFactory/test_dgs_vsc_native_measurements.py), [eventos](../../src/tests/FileFormats/PowerFactory/test_dgs_assignment_events.py) e [identidades de importación](../../src/tests/FileFormats/PowerFactory/test_dgs_import_metadata.py) sirven de base para estas comprobaciones. El criterio de cierre de cada paso debe incluir al menos una apertura por la ruta pública y, cuando cambien las ecuaciones o las referencias ejecutables, una inicialización RMS o EMT según el dominio afectado. La auditoría no certifica la cobertura de todas las familias DGS ni la equivalencia de todas sus trayectorias.
