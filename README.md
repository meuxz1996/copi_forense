# 🕵️‍♂️ Forensic Edu-Tool v2.0

**Forensic Edu-Tool** es una herramienta interactiva, profesional y educativa diseñada para estudiantes, profesores y profesionales de la informática forense. 

A diferencia de las herramientas tradicionales que operan como "cajas negras", esta herramienta fue diseñada con una **filosofía didáctica**: antes de ejecutar cualquier operación a bajo nivel, el sistema detiene el proceso, muestra en pantalla el comando nativo de Linux que va a utilizar y explica *por qué* es importante dentro de la cadena de custodia forense.

## 🌟 Características Principales

### 1. Adquisición Forense Tolerante a Fallos (Chunking Dinámico)
Realiza copias bit a bit (`.dd`) de cualquier evidencia. 
* **Pre-Check Inteligente:** Analiza matemáticamente si tienes espacio libre suficiente en tu disco de destino antes de iniciar, evitando corrupciones por falta de almacenamiento.
* **Auto-Fragmentación (FAT32):** Si detecta que vas a guardar la evidencia en un disco FAT32, aplica automáticamente "Chunking" fragmentando la imagen en partes de 2GB para evadir el límite arquitectónico de 4GB.
* **Tolerancia a fallos:** Intenta la copia en orden de prioridad usando `dc3dd`, luego `dcfldd`, y finalmente herramientas estándar de Unix (`dd` + `split`) como respaldo.

### 2. Candado Forense Seguro (Write Blocker por Software)
Aísla la evidencia original sin arruinar su Hash. Combina tres técnicas para evitar que el Sistema Operativo (como GNOME/udisks2) contamine la evidencia:
1. Desmontaje forzado (`umount`).
2. Bloqueo de escritura a nivel de kernel (`blockdev --setro`).
3. Modificación de permisos de los nodos del sistema operativo (`chmod 444 /dev/sdX`).

### 3. Verificación de Integridad (Comparador de Hashes)
Incluye un motor multi-hilo con animaciones que permite recalcular la firma **SHA-256** de una memoria física o de un archivo `.dd` meses después de la adquisición para compararlo con el Hash original y garantizar matemáticamente que la evidencia no ha sido manipulada.

### 4. Gestor de Evidencias Integrado (Formateo Profundo)
No dependas de herramientas de terceros para preparar tus discos repositorio. Incluye un módulo que destruye rastros de formatos anteriores (`wipefs`), crea nuevas tablas de partición MBR y formatea limpiamente en `FAT32`.

### 5. Bitácora de Auditoría Legal
Cada clic, bloqueo, error y éxito se registra automáticamente en un archivo inmutable (`auditoria_forense.log`) con marcas de tiempo (Timestamp). Un registro vital para documentar y defender el peritaje en un tribunal.

---

## 🛠️ Requisitos Previos

Esta herramienta es multiplataforma a nivel de Linux y cuenta con un detector automático de dependencias. Requiere tener instalado Python 3 y `dc3dd`.

**Para Debian / Ubuntu / Kali Linux:**
```bash
sudo apt update
sudo apt install dc3dd python3
```

**Para Fedora / RHEL / CentOS:**
```bash
sudo dnf install dc3dd python3
```

**Para Arch Linux / Manjaro:**
```bash
sudo pacman -S dc3dd python3
```

*(Herramientas nativas del sistema como `lsblk`, `blockdev`, `wipefs` y `parted` ya vienen preinstaladas en casi todas las distribuciones).*

---

## 🚀 Instalación y Uso

1. Clona o descarga este repositorio.
2. Navega al directorio de la herramienta en tu terminal:
   ```bash
   cd copi_forense
   ```
3. Ejecuta el script con privilegios de superusuario (root es obligatorio para interactuar a nivel de hardware/bloque):
   ```bash
   sudo python3 copia_forense.py
   ```
4. Navega por el menú interactivo.

---

## ⚖️ Aviso Legal / Disclaimer

Esta herramienta ha sido creada con **fines puramente educativos y didácticos**. Aunque utiliza los estándares más altos del peritaje informático (Bloqueo de nodos, Hashing on-the-fly, Auditoría log), el autor no asume responsabilidad por la validez procesal de las evidencias adquiridas mediante este script en un entorno de tribunal real. Para casos de extremo nivel legal, se recomienda acompañar el proceso con *Hardware Write Blockers* (Bloqueadores Físicos).
