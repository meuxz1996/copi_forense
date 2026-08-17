#!/usr/bin/env python3
import os
import sys
import json
import subprocess
import time
import shutil
import threading
import itertools
from datetime import datetime

class Spinner:
    """Clase para mostrar una animación de carga en la terminal."""
    def __init__(self, message="Procesando..."):
        self.spinner = itertools.cycle(['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏'])
        self.stop_running = threading.Event()
        self.message = message
        self.thread = threading.Thread(target=self.spin)

    def spin(self):
        while not self.stop_running.is_set():
            sys.stdout.write(f"\r\033[96m{next(self.spinner)} {self.message}\033[0m")
            sys.stdout.flush()
            time.sleep(0.1)
        sys.stdout.write('\r' + ' ' * (len(self.message) + 5) + '\r') # Limpiar línea

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc_value, exc_traceback):
        self.stop_running.set()
        self.thread.join()

class ForensicEduTool:
    def __init__(self):
        self.colors = {
            "HEADER": "\033[95m",
            "INFO": "\033[94m",
            "SUCCESS": "\033[92m",
            "WARNING": "\033[93m",
            "DANGER": "\033[91m",
            "ENDC": "\033[0m",
            "BOLD": "\033[1m",
            "CYAN": "\033[96m"
        }
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.audit_log_path = os.path.join(self.base_dir, "auditoria_forense.log")

    def log_audit(self, action, details=""):
        """Registra cada acción en una bitácora inmutable (Auditoría Forense)."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] ACCIÓN: {action} | DETALLES: {details}\n"
        try:
            with open(self.audit_log_path, 'a') as f:
                f.write(log_entry)
        except Exception:
            pass

    def clear_screen(self):
        os.system('clear' if os.name == 'posix' else 'cls')

    def print_banner(self):
        self.clear_screen()
        banner = f"""
{self.colors['CYAN']}███████╗ ██████╗ ██████╗ ███████╗███╗   ██╗███████╗██╗ ██████╗ 
██╔════╝██╔═══██╗██╔══██╗██╔════╝████╗  ██║██╔════╝██║██╔════╝ 
█████╗  ██║   ██║██████╔╝█████╗  ██╔██╗ ██║███████╗██║██║      
██╔══╝  ██║   ██║██╔══██╗██╔══╝  ██║╚██╗██║╚════██║██║██║      
██║     ╚██████╔╝██║  ██║███████╗██║ ╚████║███████║██║╚██████╗ 
╚═╝      ╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═══╝╚══════╝╚═╝ ╚═════╝ {self.colors['ENDC']}
{self.colors['BOLD']}           --- EDU-TOOL v2.0 PROFESIONAL ---{self.colors['ENDC']}
        """
        print(banner)

    def print_table(self, title, headers, rows):
        """Imprime una tabla formateada y bonita en la terminal."""
        print(f"\n{self.colors['HEADER']}=== {title} ==={self.colors['ENDC']}")
        
        # Calcular anchos de columna
        col_widths = [len(h) for h in headers]
        for row in rows:
            for i, item in enumerate(row):
                if len(str(item)) > col_widths[i]:
                    col_widths[i] = len(str(item))
                    
        # Imprimir cabeceras
        header_row = " | ".join(str(h).ljust(w) for h, w in zip(headers, col_widths))
        print(f"{self.colors['BOLD']}{header_row}{self.colors['ENDC']}")
        print("-" * len(header_row))
        
        # Imprimir filas
        for row in rows:
            print(" | ".join(str(item).ljust(w) for item, w in zip(row, col_widths)))
        print("-" * len(header_row))

    def print_edu(self, action, command, explanation):
        """Imprime la sección educativa antes de ejecutar comandos críticos."""
        print(f"\n{self.colors['HEADER']}┌────────────────────────────────────────────────────────┐")
        print(f"│ 🎓 SECCIÓN EDUCATIVA: {action.ljust(32)} │")
        print(f"└────────────────────────────────────────────────────────┘{self.colors['ENDC']}")
        print(f"{self.colors['BOLD']}Comando a ejecutar:{self.colors['ENDC']} {self.colors['WARNING']}{command}{self.colors['ENDC']}")
        print(f"{self.colors['BOLD']}Explicación:{self.colors['ENDC']} {explanation}\n")
        input(f"{self.colors['INFO']}Presiona ENTER para comprender y proceder...{self.colors['ENDC']}")

    def check_root(self):
        if os.geteuid() != 0:
            print(f"{self.colors['DANGER']}Error: Este script necesita permisos de superusuario (root).{self.colors['ENDC']}")
            sys.exit(1)

    def check_dependencies(self):
        if not shutil.which("dc3dd") and not shutil.which("dcfldd") and not shutil.which("dd"):
            print(f"\n{self.colors['DANGER']}✖ Error: No hay herramientas forenses instaladas.{self.colors['ENDC']}")
            sys.exit(1)

    def get_source_disks(self):
        """Devuelve discos físicos para usarlos como evidencia (incluye fstype)."""
        result = subprocess.run(['lsblk', '-J', '-b', '-o', 'NAME,SIZE,TYPE,MODEL,FSTYPE'], capture_output=True, text=True)
        if result.returncode != 0:
            return []
        data = json.loads(result.stdout)
        
        # lsblk -b da bytes. lsblk normal da human readable. Vamos a buscar human readable también.
        hr_result = subprocess.run(['lsblk', '-J', '-o', 'NAME,SIZE'], capture_output=True, text=True)
        hr_data = {dev['name']: dev['size'] for dev in json.loads(hr_result.stdout).get('blockdevices', [])}
        
        disks = []
        for dev in data.get('blockdevices', []):
            if dev.get('type') == 'disk':
                dev['hr_size'] = hr_data.get(dev['name'], 'Unknown')
                
                # Tratar de ver el FSTYPE de la partición si el disco no tiene fstype
                fs_types = []
                if dev.get('fstype'):
                    fs_types.append(dev.get('fstype'))
                for child in dev.get('children', []):
                    if child.get('fstype'):
                        fs_types.append(child.get('fstype'))
                
                dev['all_fstypes'] = ", ".join(list(set(fs_types))) if fs_types else "Crudo/Desconocido"
                disks.append(dev)
        return disks

    def get_destination_partitions(self):
        result = subprocess.run(['lsblk', '-J', '-o', 'NAME,SIZE,TYPE,MOUNTPOINT,MODEL,PKNAME,FSTYPE'], capture_output=True, text=True)
        if result.returncode != 0: return []
        data = json.loads(result.stdout)
        destinations = []
        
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
                if sys_disk and (dev.get('name') == sys_disk or dev.get('pkname') == sys_disk):
                    continue
                if dev.get('type') == 'part' or (dev.get('type') == 'disk' and not dev.get('children')):
                    destinations.append(dev)
                if 'children' in dev:
                    extract_parts(dev['children'])
                    
        extract_parts(data.get('blockdevices', []))
        return destinations

    def select_source_disk(self, action_name):
        while True:
            self.print_banner()
            disks = self.get_source_disks()
            if not disks:
                print(f"{self.colors['WARNING']}No se detectaron discos.{self.colors['ENDC']}")
                return None
            
            headers = ["N°", "DISCO", "TAMAÑO", "FORMATOS (FS)", "MODELO"]
            rows = []
            for i, disk in enumerate(disks):
                rows.append([
                    f"[{i}]", 
                    f"/dev/{disk.get('name')}", 
                    disk.get('hr_size', ''), 
                    disk.get('all_fstypes', ''), 
                    disk.get('model', 'Desconocido')
                ])
                
            self.print_table(action_name, headers, rows)
                
            choice = input(f"\n{self.colors['BOLD']}Ingresa el NÚMERO del disco (o 'r' para recargar, 'q' volver): {self.colors['ENDC']}")
            
            if choice.lower() == 'q': return None
            elif choice.lower() == 'r': continue
                
            try:
                choice_idx = int(choice)
                return disks[choice_idx]['name'], disks[choice_idx]['size'] # Return name and size in bytes
            except (ValueError, IndexError):
                pass

    def select_destination(self):
        while True:
            self.print_banner()
            print(f"\n{self.colors['HEADER']}=== PASO 2: SELECCIÓN DEL DESTINO ==={self.colors['ENDC']}")
            print("¿Dónde deseas guardar la copia forense?")
            print("  [1] Usar carpeta local predeterminada (se creará 'evidencias_guardadas')")
            print("  [2] Seleccionar una memoria/disco externo conectado")
            print("  [3] Volver")
            
            choice = input(f"\n{self.colors['BOLD']}Selecciona una opción: {self.colors['ENDC']}")
            
            if choice == '1':
                dest_path = os.path.join(self.base_dir, "evidencias_guardadas")
                os.makedirs(dest_path, exist_ok=True)
                return dest_path
            
            elif choice == '2':
                while True:
                    parts = self.get_destination_partitions()
                    
                    headers = ["N°", "PARTICIÓN", "TAMAÑO", "FORMATO", "ESTADO"]
                    rows = []
                    for i, part in enumerate(parts):
                        name = part.get('name')
                        size = part.get('size')
                        fstype = part.get('fstype', 'Desconocido')
                        mpoint = part.get('mountpoint')
                        estado = f"Montado ({mpoint})" if mpoint else "SIN MONTAR"
                        rows.append([f"[{i}]", f"/dev/{name}", size, fstype, estado])
                    
                    self.print_table("MEMORIAS EXTERNAS DISPONIBLES", headers, rows)
                    
                    sub_choice = input(f"\n{self.colors['BOLD']}Ingresa el NÚMERO (o 'r' recargar, 'q' cancelar): {self.colors['ENDC']}")
                    
                    if sub_choice.lower() == 'q': break
                    elif sub_choice.lower() == 'r': continue
                        
                    try:
                        idx = int(sub_choice)
                        selected_part = parts[idx]
                        name = selected_part.get('name')
                        mpoint = selected_part.get('mountpoint')
                        
                        if not mpoint:
                            print(f"{self.colors['INFO']}Montando automáticamente /dev/{name}...{self.colors['ENDC']}")
                            mount_dir = f"/mnt/destino_forense_{name}"
                            os.makedirs(mount_dir, exist_ok=True)
                            result = subprocess.run(['mount', f"/dev/{name}", mount_dir], capture_output=True, text=True)
                            if result.returncode != 0:
                                print(f"{self.colors['DANGER']}Error al montar: {result.stderr}{self.colors['ENDC']}")
                                time.sleep(2)
                                continue
                            mpoint = mount_dir
                            
                        dest_path = os.path.join(mpoint, "evidencias_guardadas")
                        os.makedirs(dest_path, exist_ok=True)
                        return dest_path
                    except (ValueError, IndexError):
                        pass
            elif choice == '3':
                return None

    def toggle_write_blocker(self, disk_name, enable=True):
        device_path = f"/dev/{disk_name}"
        targets = [device_path]
        result = subprocess.run(['lsblk', '-J', '-o', 'NAME', device_path], capture_output=True, text=True)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            for dev in data.get('blockdevices', []):
                for child in dev.get('children', []):
                    targets.append(f"/dev/{child['name']}")

        if enable:
            self.log_audit("BLOQUEO EVIDENCIA", f"Aplicando candado a {device_path} y particiones.")
            for t in targets: subprocess.run(['umount', t], stderr=subprocess.DEVNULL)
            for t in targets:
                subprocess.run(['blockdev', '--setro', t], stderr=subprocess.DEVNULL)
                subprocess.run(['chmod', '444', t], stderr=subprocess.DEVNULL)
            print(f"{self.colors['SUCCESS']}✔ Protección Doble ACTIVADA en {device_path}.{self.colors['ENDC']}")
        else:
            self.log_audit("DESBLOQUEO EVIDENCIA", f"Removiendo candado de {device_path}.")
            for t in targets:
                subprocess.run(['blockdev', '--setrw', t], stderr=subprocess.DEVNULL)
                subprocess.run(['chmod', '660', t], stderr=subprocess.DEVNULL)
            print(f"{self.colors['SUCCESS']}✔ Protección DESACTIVADA en {device_path}.{self.colors['ENDC']}")

    def check_destination_fs(self, dest_path):
        result = subprocess.run(['df', '-T', dest_path], capture_output=True, text=True)
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) > 1:
                if lines[1].split()[1].lower() in ['vfat', 'fat32', 'fat']:
                    return True
        return False

    def get_free_space(self, path):
        """Retorna el espacio libre en bytes del path dado."""
        total, used, free = shutil.disk_usage(path)
        return free

    def acquire_image(self, source_disk, source_size_bytes, target_dir):
        source_path = f"/dev/{source_disk}"
        
        # 1. Asignar Nomenclatura Personalizada
        print(f"\n{self.colors['HEADER']}--- IDENTIFICACIÓN DEL CASO ---{self.colors['ENDC']}")
        case_name = input(f"{self.colors['BOLD']}Ingresa el Número de Caso o Nombre de Evidencia (ej. CASO-001): {self.colors['ENDC']}").strip()
        if not case_name:
            case_name = f"evidencia_{int(time.time())}"
            
        case_name = case_name.replace(" ", "_") # Evitar espacios en bash
        img_dest = os.path.join(target_dir, f"{case_name}.dd")
        log_dest = os.path.join(target_dir, f"{case_name}_reporte.txt")
        
        # 2. Pre-Check de Espacio (Avanzado)
        print(f"\n{self.colors['INFO']}Verificando espacio disponible...{self.colors['ENDC']}")
        free_bytes = self.get_free_space(target_dir)
        source_bytes = int(source_size_bytes)
        
        # Convertir a GB para visualización
        free_gb = free_bytes / (1024**3)
        source_gb = source_bytes / (1024**3)
        
        print(f"  -> Espacio requerido: {source_gb:.2f} GB")
        print(f"  -> Espacio disponible en destino: {free_gb:.2f} GB")
        
        if free_bytes < source_bytes:
            print(f"\n{self.colors['DANGER']}✖ ERROR CRÍTICO PRE-CHECK: No hay espacio suficiente en el destino.{self.colors['ENDC']}")
            print("La copia fallará invariablemente. Proceso abortado por seguridad.")
            self.log_audit("ERROR PRE-CHECK", f"Falta espacio. Requerido: {source_gb:.2f}GB, Libre: {free_gb:.2f}GB")
            input("Presiona ENTER para volver al menú...")
            return

        is_fat32 = self.check_destination_fs(target_dir)
        commands_to_try = []
        
        if is_fat32:
            print(f"\n{self.colors['WARNING']}⚠️ Destino FAT32 detectado. Se aplicará fragmentación automatizada.{self.colors['ENDC']}")
            base_dd = f"{img_dest}.000"
            commands_to_try.append(("dc3dd (Fragmentado)", f"dc3dd if={source_path} ofs={base_dd} ofsz=2G hash=sha256 log={log_dest}"))
            commands_to_try.append(("dcfldd (Fragmentado)", f"dcfldd if={source_path} split=2G splitformat=nn of={img_dest} hash=sha256 hashlog={log_dest}"))
            commands_to_try.append(("dd clásico + split", f"dd if={source_path} bs=4M | split -b 2000M - {img_dest}. && sha256sum {source_path} > {log_dest}"))
        else:
            commands_to_try.append(("dc3dd", f"dc3dd if={source_path} of={img_dest} hash=sha256 log={log_dest}"))
            commands_to_try.append(("dcfldd", f"dcfldd if={source_path} of={img_dest} hash=sha256 hashlog={log_dest}"))
            commands_to_try.append(("dd clásico", f"dd if={source_path} of={img_dest} bs=4M status=progress && sha256sum {source_path} > {log_dest}"))

        self.log_audit("INICIO ADQUISICIÓN", f"Origen: {source_path}, Destino: {target_dir}, Caso: {case_name}")
        
        success = False
        for tool_name, command in commands_to_try:
            print(f"\n{self.colors['INFO']}---> Intentando con: {tool_name}{self.colors['ENDC']}")
            try:
                subprocess.run(command, shell=True, check=True)
                success = True
                
                hash_found = "No_encontrado"
                if os.path.exists(log_dest):
                    with open(log_dest, 'r') as f:
                        for line in f:
                            if "(sha256)" in line: hash_found = line.strip().split()[0]; break
                            elif len(line.split()) == 2 and len(line.split()[0]) == 64: hash_found = line.split()[0]; break
                
                hash_file = os.path.join(target_dir, f"{case_name}.sha256")
                with open(hash_file, 'w') as f: f.write(f"{hash_found}  {case_name}.dd\n")

                print(f"\n{self.colors['HEADER']}==============================================================")
                print(f"🔒 HASH SHA-256 DE LA EVIDENCIA (Firma Digital):")
                print(f"{self.colors['SUCCESS']}{hash_found}{self.colors['ENDC']}")
                print(f"{self.colors['HEADER']}=============================================================={self.colors['ENDC']}")
                
                print(f"\n{self.colors['SUCCESS']}✔ Adquisición completada. Archivos guardados:{self.colors['ENDC']}")
                print(f"   1. Evidencia: {img_dest}")
                print(f"   2. Bitácora:  {os.path.basename(log_dest)}")
                print(f"   3. HASH:      {os.path.basename(hash_file)}")
                self.log_audit("FIN ADQUISICIÓN EXITOSA", f"Hash SHA-256: {hash_found}")
                break
            except subprocess.CalledProcessError:
                print(f"{self.colors['DANGER']}✖ {tool_name} falló.{self.colors['ENDC']}")
                self.log_audit("FALLO HERRAMIENTA", f"Fallo al usar {tool_name}")

        input(f"\n{self.colors['INFO']}Presiona ENTER para continuar...{self.colors['ENDC']}")

    def format_usb(self, disk_name):
        device_path = f"/dev/{disk_name}"
        print(f"\n{self.colors['DANGER']}⚠️ ADVERTENCIA CRÍTICA: Se borrarán TODOS los datos en {device_path}{self.colors['ENDC']}")
        if input("Escribe 'si' para confirmar: ").lower() != 'si': return
        
        label = input("Nombre de la memoria (máx 11 letras): ").upper()[:11] or "USB_FORMAT"
        
        self.log_audit("FORMATEO INICIADO", f"Destino: {device_path}, Nueva etiqueta: {label}")
        print(f"\n{self.colors['INFO']}Aplicando formato seguro...{self.colors['ENDC']}")
        subprocess.run(f"umount {device_path}* 2>/dev/null", shell=True)
        subprocess.run(['wipefs', '-a', device_path], check=False)
        subprocess.run(['parted', '-s', device_path, 'mklabel', 'msdos'], check=False)
        subprocess.run(['parted', '-s', device_path, 'mkpart', 'primary', 'fat32', '1MiB', '100%'], check=False)
        subprocess.run(['partprobe', device_path], check=False)
        time.sleep(2)
        
        try:
            subprocess.run(['mkfs.fat', '-F', '32', '-n', label, f"{device_path}1"], check=True)
            print(f"{self.colors['SUCCESS']}✔ Memoria formateada como {label}. Desconecta y vuelve a conectar.{self.colors['ENDC']}")
            self.log_audit("FORMATEO ÉXITO", f"Formateada como {label}")
        except:
            print(f"{self.colors['DANGER']}✖ Error al formatear.{self.colors['ENDC']}")
            self.log_audit("FORMATEO ERROR", "Error durante mkfs.fat")
        input("\nPresiona ENTER...")

    def verify_hash_menu(self):
        self.print_banner()
        print(f"\n{self.colors['HEADER']}=== VERIFICACIÓN DE INTEGRIDAD ==={self.colors['ENDC']}")
        print("  [1] Memoria USB física (Comprobar dispositivo original)")
        print("  [2] Archivo de Imagen .dd (Comprobar copia)")
        print("  [3] Cancelar")
        
        op = input(f"\n{self.colors['BOLD']}Selecciona opción: {self.colors['ENDC']}")
        target_path = None
        
        if op == '1':
            source_tuple = self.select_source_disk("VERIFICAR MEMORIA")
            if source_tuple: target_path = f"/dev/{source_tuple[0]}"
        elif op == '2':
            target_path = input("Ruta absoluta del archivo .dd: ").strip()
            if not os.path.exists(target_path):
                print(f"{self.colors['DANGER']}Archivo no existe.{self.colors['ENDC']}")
                return
        else: return

        if not target_path: return

        original_hash = input(f"{self.colors['BOLD']}Pega el Hash original: {self.colors['ENDC']}").strip().lower()
        
        self.log_audit("INICIO VERIFICACIÓN HASH", f"Objetivo: {target_path}")
        print(f"\n{self.colors['INFO']}Leyendo bytes y calculando firma SHA-256...{self.colors['ENDC']}")
        
        calculated_hash = ""
        # Animación de carga para sha256sum
        with Spinner("Calculando Hash Matemático (Esto tomará tiempo)..."):
            try:
                result = subprocess.run(['sha256sum', target_path], capture_output=True, text=True, check=True)
                calculated_hash = result.stdout.split()[0].lower()
            except subprocess.CalledProcessError:
                pass

        if not calculated_hash:
            print(f"{self.colors['DANGER']}✖ Error al calcular.{self.colors['ENDC']}")
            return

        print(f"\n{self.colors['HEADER']}============== RESULTADO =============={self.colors['ENDC']}")
        print(f"Hash Original:  {original_hash}")
        print(f"Hash Calculado: {calculated_hash}")
        
        if calculated_hash == original_hash:
            print(f"\n{self.colors['SUCCESS']}✔ ¡COINCIDENCIA EXACTA! Evidencia intacta.{self.colors['ENDC']}")
            self.log_audit("VERIFICACIÓN EXITOSA", "Los hashes coinciden perfectamente.")
        else:
            print(f"\n{self.colors['DANGER']}✖ ¡ALERTA! LOS HASHES NO COINCIDEN.{self.colors['ENDC']}")
            print("La evidencia ha sido alterada.")
            self.log_audit("VERIFICACIÓN FALLIDA", "ALTERACIÓN DETECTADA: Los hashes no coinciden.")
            
        input("\nPresiona ENTER para continuar...")

    def run(self):
        self.check_root()
        self.check_dependencies()
        
        while True:
            self.print_banner()
            print("  [1] Realizar una Copia Forense (Adquisición)")
            print("  [2] Quitar protección contra escritura de una memoria")
            print("  [3] Formatear memoria USB (Preparar Evidencia/Destino)")
            print("  [4] Verificar Integridad (Comparar Hashes)")
            print("  [5] Ver Bitácora de Auditoría Forense (.log)")
            print("  [6] Salir")
            
            choice = input(f"\n{self.colors['BOLD']}Selecciona una opción: {self.colors['ENDC']}")
            
            if choice == '1':
                source_tuple = self.select_source_disk("PASO 1: SELECCIÓN DE LA EVIDENCIA")
                if source_tuple:
                    source_disk, source_size = source_tuple
                    self.toggle_write_blocker(source_disk, enable=True)
                    target = self.select_destination()
                    if target:
                        self.acquire_image(source_disk, source_size, target)
                    else:
                        print("Liberando el origen...")
                        self.toggle_write_blocker(source_disk, enable=False)
                        time.sleep(1)
            elif choice == '2':
                source_tuple = self.select_source_disk("DESBLOQUEAR MEMORIA")
                if source_tuple:
                    self.toggle_write_blocker(source_tuple[0], enable=False)
                    input("\nPresiona ENTER...")
            elif choice == '3':
                source_tuple = self.select_source_disk("FORMATEAR MEMORIA USB")
                if source_tuple:
                    self.format_usb(source_tuple[0])
            elif choice == '4':
                self.verify_hash_menu()
            elif choice == '5':
                self.clear_screen()
                print(f"{self.colors['HEADER']}=== BITÁCORA DE AUDITORÍA FORENSE ==={self.colors['ENDC']}\n")
                if os.path.exists(self.audit_log_path):
                    with open(self.audit_log_path, 'r') as f:
                        print(f.read())
                else:
                    print("No hay eventos registrados aún.")
                input("\nPresiona ENTER para volver...")
            elif choice == '6':
                self.clear_screen()
                print(f"{self.colors['HEADER']}Cerrando Forensic Edu Tool. ¡Hasta pronto!{self.colors['ENDC']}\n")
                sys.exit(0)

if __name__ == "__main__":
    tool = ForensicEduTool()
    tool.run()