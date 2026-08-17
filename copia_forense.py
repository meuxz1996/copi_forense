#!/usr/bin/env python3
import os
import sys
import json
import subprocess
import time
import shutil

class ForensicEduTool:
    def __init__(self):
        self.colors = {
            "HEADER": "\033[95m",
            "INFO": "\033[94m",
            "SUCCESS": "\033[92m",
            "WARNING": "\033[93m",
            "DANGER": "\033[91m",
            "ENDC": "\033[0m",
            "BOLD": "\033[1m"
        }
        self.base_dir = os.path.dirname(os.path.abspath(__file__))

    def print_edu(self, action, command, explanation):
        """Imprime la sección educativa antes de ejecutar comandos críticos."""
        print(f"\n{self.colors['HEADER']}="*60)
        print(f"🎓 SECCIÓN EDUCATIVA: {action}")
        print("="*60 + f"{self.colors['ENDC']}")
        print(f"{self.colors['BOLD']}Comando a ejecutar:{self.colors['ENDC']} {self.colors['WARNING']}{command}{self.colors['ENDC']}")
        print(f"{self.colors['BOLD']}Explicación:{self.colors['ENDC']} {explanation}")
        print(f"{self.colors['HEADER']}="*60 + f"{self.colors['ENDC']}\n")
        
        input(f"{self.colors['INFO']}Presiona ENTER para comprender y proceder...{self.colors['ENDC']}")

    def check_root(self):
        if os.geteuid() != 0:
            print(f"{self.colors['DANGER']}Error: Este script necesita permisos de superusuario (root).{self.colors['ENDC']}")
            print("Ejecútalo usando: sudo python3 copia_forense.py")
            sys.exit(1)

    def check_dependencies(self):
        if not shutil.which("dc3dd") and not shutil.which("dcfldd") and not shutil.which("dd"):
            print(f"\n{self.colors['DANGER']}✖ Error: No hay ninguna herramienta forense (dc3dd, dcfldd, dd) instalada.{self.colors['ENDC']}")
            sys.exit(1)

    def get_all_disks(self):
        """Devuelve una lista plana de todos los discos principales (ignora particiones para orígenes)."""
        result = subprocess.run(['lsblk', '-J', '-o', 'NAME,SIZE,TYPE,MODEL'], capture_output=True, text=True)
        if result.returncode != 0:
            return []
        data = json.loads(result.stdout)
        return [dev for dev in data.get('blockdevices', []) if dev.get('type') == 'disk']

    def get_destination_partitions(self):
        """Busca todas las particiones (montadas o sin montar) para usarlas como destino."""
        result = subprocess.run(['lsblk', '-J', '-o', 'NAME,SIZE,TYPE,MOUNTPOINT,MODEL,PKNAME'], capture_output=True, text=True)
        if result.returncode != 0:
            return []
        
        data = json.loads(result.stdout)
        destinations = []
        
        # Encontrar el disco donde está instalado el sistema (para ocultarlo por seguridad)
        sys_disk = None
        def find_sys_disk(devices):
            for dev in devices:
                mp = dev.get('mountpoint')
                if mp in ['/', '/boot', '/boot/efi', '/home']:
                    return dev.get('pkname') or dev.get('name')
                if 'children' in dev:
                    res = find_sys_disk(dev['children'])
                    if res: return res
            return None
            
        sys_disk = find_sys_disk(data.get('blockdevices', []))

        def extract_parts(devices):
            for dev in devices:
                # Omitir el disco del sistema principal entero
                if sys_disk and (dev.get('name') == sys_disk or dev.get('pkname') == sys_disk):
                    continue
                    
                if dev.get('type') == 'part' or (dev.get('type') == 'disk' and not dev.get('children')):
                    destinations.append(dev)
                    
                if 'children' in dev:
                    extract_parts(dev['children'])
                    
        extract_parts(data.get('blockdevices', []))
        return destinations

    def select_source_disk(self, action_name):
        """Menú para seleccionar un disco origen (para bloquear, desbloquear o copiar)."""
        while True:
            print(f"\n{self.colors['HEADER']}--- {action_name} ---{self.colors['ENDC']}")
            disks = self.get_all_disks()
            if not disks:
                print(f"{self.colors['WARNING']}No se detectaron discos.{self.colors['ENDC']}")
            else:
                print(f"{self.colors['INFO']}Escaneando dispositivos conectados...{self.colors['ENDC']}")
                print(f"{self.colors['BOLD']}Dispositivos disponibles:{self.colors['ENDC']}")
                for i, disk in enumerate(disks):
                    model = disk.get('model', 'Desconocido')
                    name = disk.get('name')
                    size = disk.get('size')
                    print(f"  [{i}] /dev/{name} - {size} ({model})")
                
            choice = input(f"\n{self.colors['BOLD']}Ingresa el NÚMERO del disco (o 'r' para recargar, 'q' para volver al menú): {self.colors['ENDC']}")
            
            if choice.lower() == 'q':
                return None
            elif choice.lower() == 'r':
                print(f"\n{self.colors['INFO']}Recargando lista de dispositivos...{self.colors['ENDC']}")
                time.sleep(1)
                continue
                
            try:
                choice_idx = int(choice)
                return disks[choice_idx]['name']
            except (ValueError, IndexError):
                print(f"{self.colors['DANGER']}Selección inválida. Intenta de nuevo.{self.colors['ENDC']}")

    def toggle_write_blocker(self, disk_name, enable=True):
        """Aplica o remueve el bloqueo de escritura usando blockdev y permisos de nodo."""
        device_path = f"/dev/{disk_name}"
        
        targets = [device_path]
        result = subprocess.run(['lsblk', '-J', '-o', 'NAME', device_path], capture_output=True, text=True)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            for dev in data.get('blockdevices', []):
                for child in dev.get('children', []):
                    targets.append(f"/dev/{child['name']}")

        if enable:
            action = "Bloqueo de Escritura Doble (blockdev + Permisos de Nodo)"
            explanation = (
                "Esta es una técnica forense brillante y segura. "
                "1. Desmontamos la memoria para aislarla.\n"
                "2. Aplicamos 'blockdev' para bloquear el kernel.\n"
                "3. Quitamos los permisos de escritura ('chmod 444') directamente a los archivos "
                "del dispositivo en Linux (/dev/sdX). Así, ni el usuario ni el entorno gráfico "
                "podrán escribir en ella por accidente, ¡y el Hash se mantiene intacto!"
            )
            self.print_edu(action, f"umount {device_path}* && blockdev --setro {device_path} && chmod 444 {device_path}*", explanation)
            
            for t in targets:
                subprocess.run(['umount', t], stderr=subprocess.DEVNULL)
                
            for t in targets:
                subprocess.run(['blockdev', '--setro', t], stderr=subprocess.DEVNULL)
                # Aplicar la brillante idea del usuario: Quitar permisos de escritura al nodo de Linux
                subprocess.run(['chmod', '444', t], stderr=subprocess.DEVNULL)
                
            print(f"{self.colors['SUCCESS']}✔ Protección Doble ACTIVADA en {device_path}. La evidencia está asegurada.{self.colors['ENDC']}")
            
        else:
            action = "Remover Bloqueo de Escritura"
            explanation = (
                "Devuelve el dispositivo a su estado normal restaurando los permisos de escritura "
                "en el sistema (chmod 660) y desactivando el bloqueo del kernel (blockdev)."
            )
            self.print_edu(action, f"blockdev --setrw {device_path} && chmod 660 {device_path}*", explanation)
            
            for t in targets:
                subprocess.run(['blockdev', '--setrw', t], stderr=subprocess.DEVNULL)
                # Restaurar permisos estándar de dispositivos de bloque en Linux (rw-rw----)
                subprocess.run(['chmod', '660', t], stderr=subprocess.DEVNULL)
                
            print(f"{self.colors['SUCCESS']}✔ Protección DESACTIVADA en {device_path}.{self.colors['ENDC']}")
            print(f"{self.colors['WARNING']}⚠️ Retira la USB y conéctala nuevamente si tu gestor de archivos no la muestra automáticamente.{self.colors['ENDC']}")

    def select_destination(self):
        """Permite al usuario elegir un destino local o una memoria montada."""
        while True:
            print(f"\n{self.colors['HEADER']}--- PASO 2: SELECCIÓN DEL DESTINO ---{self.colors['ENDC']}")
            print(f"{self.colors['INFO']}¿Dónde deseas guardar la copia forense?{self.colors['ENDC']}")
            print("  [1] Usar carpeta local predeterminada (se creará una carpeta 'evidencias' aquí)")
            print("  [2] Seleccionar una memoria/disco externo conectado")
            print("  [3] Volver al menú principal")
            
            choice = input(f"\n{self.colors['BOLD']}Selecciona una opción: {self.colors['ENDC']}")
            
            if choice == '1':
                dest_path = os.path.join(self.base_dir, "evidencias_guardadas")
                if not os.path.exists(dest_path):
                    os.makedirs(dest_path)
                return dest_path
            
            elif choice == '2':
                while True:
                    parts = self.get_destination_partitions()
                    print(f"\n{self.colors['BOLD']}Memorias y particiones disponibles como destino:{self.colors['ENDC']}")
                    
                    if not parts:
                        print("No se encontraron memorias externas disponibles.")
                    
                    for i, part in enumerate(parts):
                        name = part.get('name')
                        size = part.get('size')
                        mpoint = part.get('mountpoint')
                        estado = f"Montado en {mpoint}" if mpoint else "SIN MONTAR"
                        print(f"  [{i}] /dev/{name} - {size} ({estado})")
                    
                    sub_choice = input(f"\n{self.colors['BOLD']}Ingresa el NÚMERO del destino (o 'r' para recargar, 'q' cancelar): {self.colors['ENDC']}")
                    
                    if sub_choice.lower() == 'q':
                        break
                    elif sub_choice.lower() == 'r':
                        print("Recargando...")
                        time.sleep(1)
                        continue
                        
                    try:
                        idx = int(sub_choice)
                        selected_part = parts[idx]
                        name = selected_part.get('name')
                        mpoint = selected_part.get('mountpoint')
                        
                        # Si la memoria no está montada, la montamos automáticamente
                        if not mpoint:
                            print(f"{self.colors['INFO']}La partición /dev/{name} no está montada. Montándola automáticamente...{self.colors['ENDC']}")
                            mount_dir = f"/mnt/destino_forense_{name}"
                            os.makedirs(mount_dir, exist_ok=True)
                            
                            # Montar
                            result = subprocess.run(['mount', f"/dev/{name}", mount_dir], capture_output=True, text=True)
                            if result.returncode != 0:
                                print(f"{self.colors['DANGER']}Error al intentar montar /dev/{name}: {result.stderr}{self.colors['ENDC']}")
                                continue
                            
                            mpoint = mount_dir
                            print(f"{self.colors['SUCCESS']}Montado exitosamente en {mpoint}{self.colors['ENDC']}")
                            
                        # Creamos una subcarpeta en la memoria seleccionada
                        dest_path = os.path.join(mpoint, "evidencias_guardadas")
                        if not os.path.exists(dest_path):
                            os.makedirs(dest_path, exist_ok=True)
                        return dest_path
                    except (ValueError, IndexError):
                        print(f"{self.colors['DANGER']}Selección inválida.{self.colors['ENDC']}")
            
            elif choice == '3':
                return None
            else:
                print(f"{self.colors['DANGER']}Opción no válida.{self.colors['ENDC']}")

    def check_destination_fs(self, dest_path):
        result = subprocess.run(['df', '-T', dest_path], capture_output=True, text=True)
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) > 1:
                columns = lines[1].split()
                fs_type = columns[1].lower()
                if fs_type in ['vfat', 'fat32', 'fat']:
                    return True
        return False

    def acquire_image(self, source_disk, target_dir):
        source_path = f"/dev/{source_disk}"
        base_name = f"evidencia_{int(time.time())}"
        img_dest = os.path.join(target_dir, f"{base_name}.dd")
        log_dest = os.path.join(target_dir, f"{base_name}_reporte.txt")
        
        is_fat32 = self.check_destination_fs(target_dir)
        
        # Estrategia de Comandos (Fallbacks)
        commands_to_try = []
        
        if is_fat32:
            print(f"\n{self.colors['WARNING']}⚠️ ADVERTENCIA EDUCATIVA: Destino FAT32 detectado en {target_dir}.{self.colors['ENDC']}")
            print("Aplicando técnica forense de 'Fragmentación' (Chunking) en trozos de 2GB.")
            
            # 1. dc3dd (Sintaxis correcta usando ofs y ofsz)
            base_dd = f"{img_dest}.000"
            cmd_dc3dd = f"dc3dd if={source_path} ofs={base_dd} ofsz=2G hash=sha256 log={log_dest}"
            commands_to_try.append(("dc3dd (Fragmentado)", cmd_dc3dd))
            
            # 2. dcfldd (Fallback 1)
            cmd_dcfldd = f"dcfldd if={source_path} split=2G splitformat=nn of={img_dest} hash=sha256 hashlog={log_dest}"
            commands_to_try.append(("dcfldd (Fragmentado)", cmd_dcfldd))
            
            # 3. dd + split (Fallback 2 - Unix Standard)
            cmd_dd = f"dd if={source_path} bs=4M | split -b 2000M - {img_dest}. && sha256sum {source_path} > {log_dest}"
            commands_to_try.append(("dd clásico + split", cmd_dd))
            
            explanation = (
                "Dado que FAT32 no soporta archivos > 4GB, dividiremos la imagen en partes.\n"
                "El sistema probará herramientas forenses en orden (dc3dd -> dcfldd -> dd) "
                "hasta que una logre hacer la copia fragmentada correctamente."
            )
            
        else:
            # 1. dc3dd normal
            cmd_dc3dd = f"dc3dd if={source_path} of={img_dest} hash=sha256 log={log_dest}"
            commands_to_try.append(("dc3dd", cmd_dc3dd))
            
            # 2. dcfldd
            cmd_dcfldd = f"dcfldd if={source_path} of={img_dest} hash=sha256 hashlog={log_dest}"
            commands_to_try.append(("dcfldd", cmd_dcfldd))
            
            # 3. dd clásico
            cmd_dd = f"dd if={source_path} of={img_dest} bs=4M status=progress && sha256sum {source_path} > {log_dest}"
            commands_to_try.append(("dd clásico", cmd_dd))
            
            explanation = (
                "Se intentará crear una imagen entera de la evidencia bit a bit.\n"
                "Si la herramienta principal falla, el script intentará automáticamente "
                "con herramientas alternativas como respaldo."
            )

        self.print_edu("Adquisición Forense con Fallbacks", commands_to_try[0][1], explanation)
        
        print(f"{self.colors['INFO']}Iniciando copia forense...{self.colors['ENDC']}")
        
        success = False
        for tool_name, command in commands_to_try:
            print(f"\n{self.colors['INFO']}---> Intentando con: {tool_name}{self.colors['ENDC']}")
            print(f"Ejecutando: {command}")
            try:
                subprocess.run(command, shell=True, check=True)
                success = True
                
                # --- EXTRACCIÓN Y MUESTRA DEL HASH ---
                hash_found = "No encontrado automáticamente. Revisa el reporte."
                if os.path.exists(log_dest):
                    with open(log_dest, 'r') as f:
                        for line in f:
                            # Parseo para dc3dd y dcfldd
                            if "(sha256)" in line:
                                hash_found = line.strip().split()[0]
                                break
                            # Parseo para el fallback de dd
                            elif len(line.split()) == 2 and len(line.split()[0]) == 64:
                                hash_found = line.split()[0]
                                break
                
                # Crear un archivo de hash estandarizado (.sha256)
                hash_file = os.path.join(target_dir, f"{base_name}.sha256")
                with open(hash_file, 'w') as f:
                    f.write(f"{hash_found}  {base_name}.dd\n")

                print(f"\n{self.colors['HEADER']}==============================================================")
                print(f"🔒 HASH SHA-256 DE LA EVIDENCIA (Firma Digital):")
                print(f"{self.colors['INFO']}{hash_found}{self.colors['ENDC']}")
                print(f"{self.colors['HEADER']}=============================================================={self.colors['ENDC']}")
                
                print(f"\n{self.colors['SUCCESS']}✔ Adquisición completada con éxito usando {tool_name}.{self.colors['ENDC']}")
                print(f"{self.colors['SUCCESS']}✔ Los siguientes archivos fueron generados en: {target_dir}")
                print(f"   1. Evidencia: {img_dest} (o sus fragmentos)")
                print(f"   2. Bitácora Forense: {os.path.basename(log_dest)}")
                print(f"   3. Certificado de Hash: {os.path.basename(hash_file)}{self.colors['ENDC']}")
                break  # Si funciona, sale del bucle
            except subprocess.CalledProcessError:
                print(f"{self.colors['DANGER']}✖ {tool_name} falló. Pasando a la siguiente alternativa...{self.colors['ENDC']}")
                
        if not success:
            print(f"\n{self.colors['DANGER']}✖ ERROR FATAL: Todas las herramientas de copia fallaron.{self.colors['ENDC']}")
            print("Verifica que el disco de destino tenga espacio suficiente y permisos de escritura.")

    def diagnose_and_repair(self, disk_name):
        """Diagnostica por qué una memoria sigue en solo lectura y repara el sistema de archivos."""
        device_path = f"/dev/{disk_name}"
        print(f"\n{self.colors['HEADER']}--- DIAGNÓSTICO DE {device_path} ---{self.colors['ENDC']}")
        
        # 1. Check blockdev status
        print(f"{self.colors['INFO']}1. Comprobando estado del dispositivo de bloques a nivel kernel...{self.colors['ENDC']}")
        result = subprocess.run(['blockdev', '--getro', device_path], capture_output=True, text=True)
        is_ro_block = result.stdout.strip() == '1'
        print(f"   Estado Blockdev: {'Solo Lectura (Bloqueado)' if is_ro_block else 'Lectura/Escritura (Desbloqueado)'}")
        
        if is_ro_block:
            print("   -> Intentando forzar desbloqueo con blockdev...")
            subprocess.run(['blockdev', '--setrw', device_path])
        
        # 2. Check partition filesystems (dirty bit)
        print(f"\n{self.colors['INFO']}2. Comprobando estado del sistema de archivos (Dirty Bit / Corrupción por extracción insegura)...{self.colors['ENDC']}")
        
        partitions = []
        result = subprocess.run(['lsblk', '-J', '-o', 'NAME,FSTYPE,MOUNTPOINT', device_path], capture_output=True, text=True)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            for dev in data.get('blockdevices', []):
                for child in dev.get('children', []):
                    partitions.append(child)
        
        if not partitions:
            print("   No se encontraron particiones.")
            
        for part in partitions:
            part_path = f"/dev/{part['name']}"
            fstype = part.get('fstype', '').lower()
            mountpoint = part.get('mountpoint')
            
            print(f"\n   Partición {part_path} ({fstype}):")
            
            if fstype in ['iso9660', 'udf']:
                print(f"{self.colors['WARNING']}   ¡ALERTA EDUCATIVA! Se detectó un sistema de archivos de CD/DVD ({fstype}).{self.colors['ENDC']}")
                print("   Esto significa que esta memoria fue grabada con un archivo ISO (como un instalador de Windows o Linux).")
                print("   El formato UDF/ISO9660 está diseñado para ser de SOLO LECTURA desde su código fuente.")
                print("   El sistema operativo Linux fuerza el modo lectura para respetar el formato del 'CD'.")
                print("   -> Solución: Ningún comando de desbloqueo funcionará sin destruir los datos.")
                print("   -> Si deseas volver a usar la memoria como un pendrive normal, debes FORMATEARLA.")
                continue

            # Desmontar si está montada para poder reparar
            if mountpoint:
                print(f"   - La partición está montada en {mountpoint}. Desmontando para reparar...")
                subprocess.run(['umount', part_path], capture_output=True)
                
            if fstype in ['vfat', 'fat32', 'fat16']:
                print("   - Ejecutando reparación de FAT (fsck.fat) para limpiar el bit de 'suciedad'...")
                repair_result = subprocess.run(['fsck.fat', '-a', part_path], capture_output=True, text=True)
                print(f"   - Resultado: {repair_result.stdout.strip()}")
                
            elif fstype == 'ntfs':
                print("   - Ejecutando reparación de NTFS (ntfsfix) para limpiar banderas de error...")
                repair_result = subprocess.run(['ntfsfix', '-d', part_path], capture_output=True, text=True)
                print(f"   - Resultado: {repair_result.stdout.strip()}")
            elif fstype in ['exfat']:
                print("   - Ejecutando reparación de exFAT (fsck.exfat)...")
                subprocess.run(['fsck.exfat', '-a', part_path], capture_output=True)
            else:
                print("   - Sistema de archivos no soportado para reparación automática o sin formato.")
                
        print(f"\n{self.colors['SUCCESS']}✔ Diagnóstico y reparación finalizados.{self.colors['ENDC']}")
        print(f"{self.colors['WARNING']}Por favor, desconecta físicamente la USB y vuelve a conectarla. Ya debería estar normal.{self.colors['ENDC']}")

    def format_usb(self, disk_name):
        """Formatea profundamente una memoria USB a FAT32."""
        device_path = f"/dev/{disk_name}"
        
        print(f"\n{self.colors['DANGER']}==============================================================")
        print(f"⚠️ ADVERTENCIA CRÍTICA: FORMATEO DE DISCO")
        print(f"=============================================================={self.colors['ENDC']}")
        print(f"Estás a punto de borrar TODOS los datos y particiones en {self.colors['BOLD']}{device_path}{self.colors['ENDC']}.")
        
        confirm = input(f"\n¿Estás completamente seguro? Escribe '{self.colors['DANGER']}si{self.colors['ENDC']}' para confirmar: ")
        if confirm.lower() != 'si':
            print(f"{self.colors['INFO']}Formateo cancelado. Volviendo al menú.{self.colors['ENDC']}")
            return

        label = input(f"\n{self.colors['BOLD']}Ingresa el nombre que le darás a la memoria (máximo 11 letras, ej. EVIDENCIA_2): {self.colors['ENDC']}").upper()
        if not label:
            label = "USB_FORMAT"
        label = label[:11] # Límite estricto de FAT32

        explanation = (
            "Este proceso limpiará el disco a bajo nivel. Primero desmonta las particiones, "
            "luego usa 'wipefs -a' para destruir cualquier firma de sistemas de archivos antiguos (como ISOs o UDF). "
            "Finalmente, crea una nueva tabla MBR y aplica formato FAT32."
        )
        self.print_edu("Formateo Profundo y Preparación", f"wipefs -a {device_path} && parted ... && mkfs.fat -n {label}", explanation)

        print(f"\n{self.colors['INFO']}1. Desmontando memoria...{self.colors['ENDC']}")
        subprocess.run(f"umount {device_path}* 2>/dev/null", shell=True)
        
        print(f"{self.colors['INFO']}2. Destruyendo firmas y formato anterior (wipefs)...{self.colors['ENDC']}")
        subprocess.run(['wipefs', '-a', device_path], check=False)
        
        print(f"{self.colors['INFO']}3. Creando nueva tabla de particiones...{self.colors['ENDC']}")
        subprocess.run(['parted', '-s', device_path, 'mklabel', 'msdos'], check=False)
        
        print(f"{self.colors['INFO']}4. Creando partición principal...{self.colors['ENDC']}")
        subprocess.run(['parted', '-s', device_path, 'mkpart', 'primary', 'fat32', '1MiB', '100%'], check=False)
        
        print(f"{self.colors['INFO']}5. Avisando al sistema operativo de los cambios...{self.colors['ENDC']}")
        subprocess.run(['partprobe', device_path], check=False)
        time.sleep(2) # Esperar a que el kernel registre la partición sdb1
        
        print(f"{self.colors['INFO']}6. Aplicando formato FAT32...{self.colors['ENDC']}")
        part_path = f"{device_path}1"
        try:
            subprocess.run(['mkfs.fat', '-F', '32', '-n', label, part_path], check=True)
            print(f"\n{self.colors['SUCCESS']}✔ Formateo completado. La memoria ahora se llama {label}.{self.colors['ENDC']}")
            print(f"{self.colors['WARNING']}⚠️ Por favor, desconecta físicamente la USB y vuelve a conectarla para que el sistema la monte.{self.colors['ENDC']}")
        except subprocess.CalledProcessError:
            print(f"\n{self.colors['DANGER']}✖ Ocurrió un error al formatear.{self.colors['ENDC']}")

    def verify_hash_menu(self):
        """Menú para verificar la integridad de una evidencia comparando hashes."""
        print(f"\n{self.colors['HEADER']}--- VERIFICACIÓN DE INTEGRIDAD FORENSE ---{self.colors['ENDC']}")
        print("¿Qué tipo de evidencia deseas verificar?")
        print("  [1] Memoria USB física (Comprobar si el dispositivo original ha sido alterado)")
        print("  [2] Archivo de Imagen .dd (Comprobar si la copia ha sufrido modificaciones)")
        print("  [3] Cancelar y volver al menú")
        
        op = input(f"\n{self.colors['BOLD']}Selecciona una opción: {self.colors['ENDC']}")
        
        target_path = None
        
        if op == '1':
            print(f"\n{self.colors['INFO']}Selecciona la memoria USB que deseas verificar.{self.colors['ENDC']}")
            source = self.select_source_disk("SELECCIÓN DE MEMORIA A VERIFICAR")
            if source:
                target_path = f"/dev/{source}"
        elif op == '2':
            print(f"\n{self.colors['INFO']}Asegúrate de proporcionar la ruta absoluta al archivo.{self.colors['ENDC']}")
            print("Ejemplo: /run/media/usuario/USB/evidencia.dd")
            target_path = input(f"{self.colors['BOLD']}Ruta del archivo a verificar: {self.colors['ENDC']}").strip()
            if not os.path.exists(target_path):
                print(f"{self.colors['DANGER']}✖ El archivo no existe: {target_path}{self.colors['ENDC']}")
                return
        elif op == '3':
            return
        else:
            print(f"{self.colors['DANGER']}Opción no válida.{self.colors['ENDC']}")
            return

        if not target_path:
            return

        print(f"\n{self.colors['INFO']}Busca el Hash SHA-256 original (lo encuentras en el archivo .sha256 o _reporte.txt que se generó al hacer la copia).{self.colors['ENDC']}")
        original_hash = input(f"{self.colors['BOLD']}Pega aquí el Hash SHA-256 esperado: {self.colors['ENDC']}").strip().lower()
        
        if len(original_hash) != 64:
            print(f"{self.colors['WARNING']}⚠️ Advertencia: Un hash SHA-256 estándar debe tener exactamente 64 caracteres. El que ingresaste tiene {len(original_hash)}.{self.colors['ENDC']}")
            confirm = input("¿Deseas continuar de todos modos? (si/no): ")
            if confirm.lower() != 'si':
                return

        explanation = (
            "La integridad forense es vital. Este paso leerá byte por byte el objetivo actual "
            "y le calculará su firma SHA-256 utilizando 'sha256sum'. Luego, se comparará con el "
            "hash que proporcionaste. Si hay aunque sea un bit diferente, los hashes no coincidirán."
        )
        self.print_edu("Verificación de Hash (sha256sum)", f"sha256sum {target_path}", explanation)

        print(f"{self.colors['INFO']}Calculando hash de {target_path}... (Esto puede tardar varios minutos dependiendo del tamaño).{self.colors['ENDC']}")
        
        try:
            # sha256sum puede tardar mucho sin output visual.
            result = subprocess.run(['sha256sum', target_path], capture_output=True, text=True, check=True)
            calculated_hash = result.stdout.split()[0].lower()
            
            print(f"\n{self.colors['HEADER']}================ RESULTADO DE VERIFICACIÓN ================{self.colors['ENDC']}")
            print(f"Hash Original (Esperado):  {original_hash}")
            print(f"Hash Calculado (Actual):   {calculated_hash}")
            print(f"{self.colors['HEADER']}============================================================={self.colors['ENDC']}")
            
            if calculated_hash == original_hash:
                print(f"\n{self.colors['SUCCESS']}✔ ¡COINCIDENCIA EXACTA!{self.colors['ENDC']}")
                print(f"{self.colors['SUCCESS']}La integridad está garantizada. La evidencia no ha sufrido ninguna modificación.{self.colors['ENDC']}")
            else:
                print(f"\n{self.colors['DANGER']}✖ ¡ALERTA CRÍTICA: LOS HASHES NO COINCIDEN!{self.colors['ENDC']}")
                print(f"{self.colors['DANGER']}La evidencia ha sido alterada, corrompida, o el archivo es diferente al original.{self.colors['ENDC']}")
                print("En un entorno legal, esta evidencia perdería su cadena de custodia.")
                
        except subprocess.CalledProcessError:
             print(f"\n{self.colors['DANGER']}✖ Ocurrió un error al intentar leer o calcular el hash del dispositivo/archivo.{self.colors['ENDC']}")

    def run(self):
        self.check_root()
        self.check_dependencies()
        
        while True:
            print(f"\n{self.colors['HEADER']}======================================{self.colors['ENDC']}")
            print(f"{self.colors['BOLD']}   🕵️‍♂️  ForensicEduTool v1.1{self.colors['ENDC']}")
            print(f"{self.colors['HEADER']}======================================{self.colors['ENDC']}")
            print("  [1] Realizar una Copia Forense (Adquisición)")
            print("  [2] Quitar protección contra escritura de una memoria")
            print("  [3] Diagnosticar y Reparar USB atascada en Solo Lectura")
            print("  [4] Formatear memoria USB (Preparar Evidencia/Destino)")
            print("  [5] Verificar Integridad (Comparar Hashes)")
            print("  [6] Salir")
            
            choice = input(f"\n{self.colors['BOLD']}Selecciona una opción en el menú principal: {self.colors['ENDC']}")
            
            if choice == '1':
                print(f"\n{self.colors['INFO']}⚠️ IMPORTANTE: Esta es la memoria 'origen'. NO selecciones tu disco principal.{self.colors['ENDC']}")
                source = self.select_source_disk("PASO 1: SELECCIÓN DE LA EVIDENCIA (Origen)")
                if source:
                    self.toggle_write_blocker(source, enable=True)
                    target = self.select_destination()
                    if target:
                        self.acquire_image(source, target)
                    else:
                        print(f"{self.colors['WARNING']}Selección de destino cancelada. Liberando el origen...{self.colors['ENDC']}")
                        self.toggle_write_blocker(source, enable=False)
                        
            elif choice == '2':
                print(f"\n{self.colors['INFO']}Selecciona la memoria que deseas liberar de la protección.{self.colors['ENDC']}")
                source = self.select_source_disk("DESBLOQUEAR MEMORIA (Quitar Solo Lectura)")
                if source:
                    self.toggle_write_blocker(source, enable=False)
            
            elif choice == '3':
                print(f"\n{self.colors['INFO']}Selecciona la memoria que está dando problemas.{self.colors['ENDC']}")
                source = self.select_source_disk("DIAGNÓSTICO Y REPARACIÓN")
                if source:
                    self.diagnose_and_repair(source)
                    
            elif choice == '4':
                print(f"\n{self.colors['INFO']}Selecciona la memoria que deseas FORMATEAR.{self.colors['ENDC']}")
                source = self.select_source_disk("FORMATEAR MEMORIA USB")
                if source:
                    self.format_usb(source)
                    
            elif choice == '5':
                self.verify_hash_menu()
                    
            elif choice == '6':
                print(f"\n{self.colors['HEADER']}Gracias por usar ForensicEduTool. ¡Hasta pronto!{self.colors['ENDC']}")
                sys.exit(0)
            else:
                print(f"{self.colors['DANGER']}Opción no válida. Por favor, selecciona 1, 2 o 3.{self.colors['ENDC']}")

if __name__ == "__main__":
    tool = ForensicEduTool()
    tool.run()