#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Checker Friends
Formato exacto: numero|MM|AAAA|CVV
Corregido error KeyError
"""

import os
import re
import random
import datetime
import csv
import requests

# ---------- CONFIGURACIÓN ----------
RUTA_INTERNA = "/data/data/com.termux/files/home/verificaciones_tarjetas/"
RUTA_PUBLICA = "/storage/emulated/0/Termux/verificaciones_tarjetas/"
ARCHIVO_LIVE = "tarjetas_live.csv"
ARCHIVO_TEXTO = "tarjetas_formato_texto.txt"
RUTAS = [RUTA_INTERNA, RUTA_PUBLICA]
COLORES = {
    "rojo": "\033[91m",
    "verde": "\033[92m",
    "amarillo": "\033[93m",
    "azul": "\033[94m",
    "cian": "\033[96m",
    "fin": "\033[0m"
}

# ---------- CREAR CARPETAS Y ARCHIVOS ----------
def preparar_almacenamiento():
    for ruta in RUTAS:
        if not os.path.exists(ruta):
            os.makedirs(ruta)
        csv_ruta = os.path.join(ruta, ARCHIVO_LIVE)
        txt_ruta = os.path.join(ruta, ARCHIVO_TEXTO)
        if not os.path.exists(csv_ruta):
            with open(csv_ruta, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(["numero_completo", "mes", "anio", "cvv", "fecha_hora", "origen", "marca", "tipo", "banco", "pais"])
        if not os.path.exists(txt_ruta):
            open(txt_ruta, "w", encoding="utf-8").close()

# ---------- ESTÉTICA ----------
def mostrar_titulo():
    os.system("clear")
    print(f"{COLORES['cian']}")
    print("╔════════════════════════════════════════╗")
    print("║             CHECKER FRIENDS            ║")
    print("╚════════════════════════════════════════╝")
    print(f"{COLORES['amarillo']}⚠️  SOLO PARA FINES EDUCATIVOS ⚠️{COLORES['fin']}\n")

# ---------- VALIDACIONES ----------
def algoritmo_luhn(numero):
    numero = re.sub(r"\D", "", numero)
    if not numero.isdigit() or len(numero) < 13 or len(numero) > 19:
        return False
    digitos = list(map(int, numero))
    digitos.reverse()
    suma = sum(d if i%2==0 else (d*2-9 if d*2>9 else d*2) for i,d in enumerate(digitos))
    return suma % 10 == 0

def validar_fecha(mes, anio):
    try:
        mes = int(mes); anio = int(anio); hoy = datetime.date.today()
        if not (1<=mes<=12): return False
        if anio < hoy.year or anio > hoy.year+5: return False
        if anio == hoy.year and mes < hoy.month: return False
        return True
    except: return False

def validar_cvv(cvv, longitud=3):
    cvv = re.sub(r"\D", "", cvv)
    return len(cvv)==longitud and cvv.isdigit()

def identificar_marca(bin_num):
    bin_num = bin_num[:6]
    if bin_num.startswith("4"): return "Visa",3
    elif bin_num[:2] in ["51","52","53","54","55"] or 2221<=int(bin_num[:4])<=2720: return "Mastercard",3
    elif bin_num[:2] in ["34","37"]: return "American Express",4
    elif bin_num[:4] in ["300","301","302","303","304","305"] or bin_num.startswith(("36","38","39")): return "Diners Club",3
    elif bin_num.startswith("65") or 644<=int(bin_num[:3])<=649 or bin_num.startswith("6011"): return "Discover",3
    elif bin_num.startswith(("3528","3589")): return "JCB",3
    else: return "Desconocida",3

def consultar_bin(bin_num):
    try:
        r = requests.get(f"https://lookup.binlist.net/{bin_num[:6]}", timeout=10)
        if r.status_code==200:
            d = r.json()
            return d.get("scheme","Desconocida").title(), d.get("type","Desconocido").title(), d.get("bank",{}).get("name","Sin datos"), d.get("country",{}).get("name","Sin datos")
    except: pass
    return "Desconocida","Desconocido","Sin datos","Sin datos"

# ---------- GESTIÓN DATOS (CORREGIDA) ----------
def ya_existe(numero):
    archivo = os.path.join(RUTA_INTERNA, ARCHIVO_LIVE)
    if not os.path.exists(archivo): return False
    num_limpio = re.sub(r"\D", "", numero)
    try:
        with open(archivo, "r", encoding="utf-8") as f:
            lector = csv.DictReader(f)
            for fila in lector:
                if "numero_completo" in fila:
                    if re.sub(r"\D", "", fila["numero_completo"]) == num_limpio:
                        return True
    except Exception:
        return False
    return False

def guardar_live(numero, mes, anio, cvv, origen, marca, tipo, banco, pais):
    fecha_hora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    linea_formato = f"{numero}|{mes}|{anio}|{cvv}"
    for ruta in RUTAS:
        with open(os.path.join(ruta, ARCHIVO_LIVE), "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([numero, mes, anio, cvv, fecha_hora, origen, marca, tipo, banco, pais])
        with open(os.path.join(ruta, ARCHIVO_TEXTO), "a", encoding="utf-8") as f:
            f.write(linea_formato + "\n")
    print(f"{COLORES['verde']}{linea_formato} ✅{COLORES['fin']}")

# ---------- FUNCIONES ----------
def verificar_una():
    print(f"\n{COLORES['azul']}--- Verificar tarjeta ---{COLORES['fin']}")
    numero = input("Número: ").strip()
    mes = input("Mes (MM): ").zfill(2).strip()
    anio = input("Año (AAAA): ").strip()
    cvv = input("CVV: ").strip()
    if ya_existe(numero):
        print(f"{COLORES['amarillo']}{numero}|{mes}|{anio}|{cvv} ℹ️ Ya registrada{COLORES['fin']}")
        return
    if algoritmo_luhn(numero) and validar_fecha(mes,anio):
        marca, long_cvv = identificar_marca(numero)
        if validar_cvv(cvv, long_cvv):
            ma, ti, ba, pa = consultar_bin(numero)
            guardar_live(numero, mes, anio, cvv, "Verificación manual", ma, ti, ba, pa)
        else:
            print(f"{COLORES['rojo']}{numero}|{mes}|{anio}|{cvv} ❌ CVV inválido{COLORES['fin']}")
    else:
        print(f"{COLORES['rojo']}{numero}|{mes}|{anio}|{cvv} ❌ No válida{COLORES['fin']}")
    input("\nPresiona Enter para continuar...")

def verificar_lote():
    print(f"\n{COLORES['azul']}--- Verificar lote ---{COLORES['fin']}")
    print("Pega líneas: número|MM|AAAA|CVV. Pulsa ENTER dos veces al terminar:")
    while True:
        linea = input().strip()
        if not linea: break
        partes = re.split(r"[| /-]+", linea)
        if len(partes)<4:
            print(f"{COLORES['rojo']}{linea} ❌ Formato incorrecto{COLORES['fin']}")
            continue
        num, mes, anio, cvv = partes[0], partes[1].zfill(2), partes[2], partes[3]
        if ya_existe(num):
            print(f"{COLORES['amarillo']}{num}|{mes}|{anio}|{cvv} ℹ️ Ya registrada{COLORES['fin']}")
            continue
        if algoritmo_luhn(num) and validar_fecha(mes,anio):
            marca, long_cvv = identificar_marca(num)
            if validar_cvv(cvv, long_cvv):
                ma, ti, ba, pa = consultar_bin(num)
                guardar_live(num, mes, anio, cvv, "Verificación por lote", ma, ti, ba, pa)
            else:
                print(f"{COLORES['rojo']}{num}|{mes}|{anio}|{cvv} ❌ CVV inválido{COLORES['fin']}")
        else:
            print(f"{COLORES['rojo']}{num}|{mes}|{anio}|{cvv} ❌ No válida{COLORES['fin']}")
    input("\nPresiona Enter para continuar...")

def consultar_base():
    print(f"\n{COLORES['azul']}--- Tarjetas guardadas ---{COLORES['fin']}")
    archivo = os.path.join(RUTA_INTERNA, ARCHIVO_TEXTO)
    if not os.path.exists(archivo) or os.path.getsize(archivo)==0:
        print(f"{COLORES['amarillo']}ℹ️ Aún no hay registros{COLORES['fin']}")
    else:
        with open(archivo, "r", encoding="utf-8") as f:
            for linea in f:
                print(f"{COLORES['verde']}{linea.strip()}{COLORES['fin']}")
    input("\nPresiona Enter para continuar...")

def agregar_manual():
    print(f"\n{COLORES['azul']}--- Agregar tarjeta externa ---{COLORES['fin']}")
    numero = input("Número: ").strip()
    mes = input("Mes (MM): ").zfill(2).strip()
    anio = input("Año (AAAA): ").strip()
    cvv = input("CVV: ").strip()
    marca = input("Marca: ").strip() or "Sin dato"
    tipo = input("Tipo: ").strip() or "Sin dato"
    banco = input("Banco: ").strip() or "Sin dato"
    pais = input("País: ").strip() or "Sin dato"
    if ya_existe(numero):
        print(f"{COLORES['amarillo']}Ya está registrada{COLORES['fin']}")
    else:
        guardar_live(numero, mes, anio, cvv, "Agregado manualmente", marca, tipo, banco, pais)
    input("\nPresiona Enter para continuar...")

def comparar_nuevas():
    print(f"\n{COLORES['azul']}--- Comparar tarjetas ---{COLORES['fin']}")
    print("Pega líneas completas o solo números. ENTER dos veces para terminar:")
    while True:
        entrada = input().strip()
        if not entrada: break
        num = re.split(r"[| /-]+", entrada)[0]
        if ya_existe(num):
            print(f"{COLORES['verde']}{entrada} ✅ Encontrada{COLORES['fin']}")
        else:
            print(f"{COLORES['rojo']}{entrada} ❌ No registrada{COLORES['fin']}")
    input("\nPresiona Enter para continuar...")

def generar_desde_bin(bin_base, cantidad, mes_fijo=None, anio_fijo=None, cvv_fijo=None):
    bin_limpio = re.sub(r"\D", "", bin_base)
    if len(bin_limpio)<6:
        print(f"{COLORES['rojo']}BIN demasiado corto{COLORES['fin']}")
        return []
    marca, long_cvv = identificar_marca(bin_limpio)
    ma, ti, ba, pa = consultar_bin(bin_limpio)
    longitud_total = 16 if marca!="American Express" else 15
    validas = []
    for _ in range(cantidad*2):
        faltantes = longitud_total - len(bin_limpio) -1
        base = bin_limpio + "".join(str(random.randint(0,9)) for _ in range(faltantes)) if faltantes>0 else bin_limpio[:longitud_total-1]
        temp = list(map(int, base))[::-1]
        suma = sum(d if i%2==0 else (d*2-9 if d*2>9 else d*2) for i,d in enumerate(temp))
        numero = base + str((10 - suma%10)%10)
        mes = mes_fijo.zfill(2) if mes_fijo else str(random.randint(1,12)).zfill(2)
        anio = anio_fijo if anio_fijo else str(datetime.date.today().year+random.randint(1,5))
        if not validar_fecha(mes,anio): continue
        cvv = cvv_fijo if cvv_fijo else "".join(str(random.randint(0,9)) for _ in range(long_cvv))
        if not validar_cvv(cvv, long_cvv): continue
        if algoritmo_luhn(numero) and not ya_existe(numero):
            validas.append((numero, mes, anio, cvv, ma, ti, ba, pa))
            if len(validas)>=cantidad: break
    return validas

# ---------- MENÚ ----------
def menu_principal():
    preparar_almacenamiento()
    while True:
        mostrar_titulo()
        print(f"{COLORES['azul']}1.{COLORES['fin']} Verificar tarjeta manualmente")
        print(f"{COLORES['azul']}2.{COLORES['fin']} Verificar lote de tarjetas")
        print(f"{COLORES['azul']}3.{COLORES['fin']} Consultar base de tarjetas LIVE")
        print(f"{COLORES['azul']}4.{COLORES['fin']} Agregar manualmente tarjetas validadas externamente")
        print(f"{COLORES['azul']}5.{COLORES['fin']} Comparar nuevas contra la base")
        print(f"{COLORES['azul']}6.{COLORES['fin']} Generar tarjetas desde BIN")
        print(f"{COLORES['azul']}7.{COLORES['fin']} Salir\n")
        opcion = input(f"{COLORES['amarillo']}Ingresa opción: {COLORES['fin']}").strip()
        if opcion=="1": verificar_una()
        elif opcion=="2": verificar_lote()
        elif opcion=="3": consultar_base()
        elif opcion=="4": agregar_manual()
        elif opcion=="5": comparar_nuevas()
        elif opcion=="6":
            bin_usuario = input("BIN (mínimo 6 dígitos): ").strip()
            cant = int(input("Cantidad: ").strip())
            mes_f = input("¿Mes fijo? (MM / vacío para aleatorio): ").strip() or None
            anio_f = input("¿Año fijo? (AAAA / vacío para aleatorio): ").strip() or None
            cvv_f = input("¿CVV fijo? (3-4 dígitos / vacío para aleatorio): ").strip() or None
            generadas = generar_desde_bin(bin_usuario, cant, mes_f, anio_f, cvv_f)
            print(f"\n{COLORES['verde']}✅ Tarjetas generadas y válidas:{COLORES['fin']}")
            for num, m, a, c, ma, ti, ba, pa in generadas:
                guardar_live(num, m, a, c, "Generado por script", ma, ti, ba, pa)
            input("\nPresiona Enter para continuar...")
        elif opcion=="7":
            print(f"{COLORES['cian']}👋 ¡Hasta luego!{COLORES['fin']}")
            break

if __name__ == "__main__":
    menu_principal()
    