# 🕵️‍♂️ ForensicEduTool (Copia Forense Educativa)

Una herramienta interactiva y educativa diseñada para estudiantes y profesionales de la informática forense. Su objetivo no es solo realizar copias de evidencia bit a bit (imágenes forenses), sino **enseñar qué sucede por debajo** en el sistema operativo durante el proceso.

## 🌟 Características

1. **Bloqueador de Escritura por Software (Write Blocker):** Protege la evidencia original bloqueando las escrituras a nivel del kernel antes de la adquisición.
2. **Detección de FAT32 (Fragmentación Inteligente):** Detecta si el disco de destino está formateado en FAT32 (que tiene un límite de 4GB por archivo) y automáticamente aplica la técnica de *Chunking* para dividir la imagen forense en partes seguras de 2GB.
3. **Hashing en Tiempo Real:** Calcula el hash SHA-256 sobre la marcha durante la copia utilizando la potente herramienta `dc3dd`.
4. **Modo Educativo:** Antes de ejecutar cualquier comando crítico a nivel de sistema, la herramienta muestra el comando exacto en Bash y explica su función forense.

## 🛠️ Requisitos Previos

Esta herramienta funciona en diversas distribuciones Linux (Debian, Ubuntu, Fedora, Arch, etc.). Requiere las siguientes dependencias (principalmente `dc3dd` y `python3`).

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

*(Otras herramientas utilizadas como `lsblk`, `blockdev`, y `df` suelen venir preinstaladas en la mayoría de distribuciones Linux).*

## 🚀 Instalación y Uso

1. Clona o descarga este repositorio.
2. Navega al directorio de la herramienta:
   ```bash
   cd copi_forense
   ```
3. Ejecuta el script con privilegios de superusuario (root es necesario para el acceso a bloques físicos):
   ```bash
   sudo python3 copia_forense.py
   ```

## 📚 Estructura del Código

- `copia_forense.py`: El script principal interactivo escrito en Python. Organizado por módulos para facilitar su lectura y comprensión.

## ⚖️ Aviso Legal / Disclaimer

Esta herramienta ha sido creada con **fines puramente educativos y didácticos**. Aunque utiliza comandos y procedimientos estándar de la industria (como `dc3dd` y `blockdev --setro`), el autor no se hace responsable de la validez legal de las evidencias adquiridas mediante este script en un entorno de tribunal real. Para casos reales críticos, se recomienda siempre el uso de bloqueadores de escritura por *Hardware*.
