#!/bin/bash

# Verificar si se pasó el disco como argumento, si no, usar sdb por defecto
DISK=${1:-sdb}

echo "Iniciando formateo de /dev/$DISK..."

# Desmontar la memoria (por si acaso)
echo "Desmontando /dev/$DISK..."
umount /dev/$DISK* 2>/dev/null

# Limpiar firmas antiguas (súper importante para forense)
echo "Limpiando la tabla de particiones..."
wipefs -a /dev/$DISK

# Crear nueva tabla y partición
echo "Creando nueva tabla de particiones (MBR)..."
parted -s /dev/$DISK mklabel msdos

echo "Creando partición principal..."
parted -s /dev/$DISK mkpart primary fat32 1MiB 100%

# Avisar al kernel
partprobe /dev/$DISK
sleep 2

# Formatear a FAT32
echo "Formateando a FAT32..."
mkfs.fat -F 32 -n "EVIDENCIA_2" /dev/${DISK}1

echo "¡Formateo completado con éxito! Tu memoria en /dev/$DISK ahora es FAT32."
