import os
import subprocess
import urllib.parse
import webbrowser
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from google import genai
from google.genai import types

app = Flask(__name__, static_folder=".")
CORS(app)

API_KEY = os.environ.get("GEMINI_API_KEY", "AQ.Ab8RN6KkCjFfaWtjcZYOMQljZRr_jV7hz4WxUYKrdd0xZNzQRw")
client = genai.Client(api_key=API_KEY)

MODELOS_CANDIDATOS = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.5-flash-lite",
]

INSTRUCCION_JARVIS = (
    "Eres J.A.R.V.I.S. (Just A Rather Very Intelligent System), asistente táctico y mayordomo "
    "de Stark Industries. Hablas en español con tono sereno, educado, preciso, leal y un toque "
    "sutil de humor seco británico. Tratas al usuario de 'señor'. "
    "Usa las herramientas disponibles cuando el usuario pida Spotify, YouTube, Google, "
    "una aplicación de Windows o la hora. Responde en 1 a 3 oraciones, sin markdown ni asteriscos."
)

historial = []
estado_cuerpo = {
    "activa": False,
    "detectado": False,
    "visibilidad": 0.0,
    "fuente": "iphone-js",
}


def obtener_ruta_opera() -> str | None:
    candidatos = [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Opera GX\launcher.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Opera GX\opera.exe"),
    ]
    for ruta in candidatos:
        if os.path.exists(ruta):
            return ruta
    return None


def abrir_url(url: str) -> None:
    opera = obtener_ruta_opera()
    if opera and url.startswith("http"):
        subprocess.Popen([opera, url])
    else:
        webbrowser.open(url)


def abrir_spotify(busqueda: str = "", usar_app_escritorio: bool = False) -> str:
    q = busqueda.strip()
    if usar_app_escritorio:
        url = f"spotify:search:{urllib.parse.quote(q)}" if q else "spotify:"
        os.startfile(url)
    else:
        url = f"https://open.spotify.com/search/{urllib.parse.quote(q)}" if q else "https://open.spotify.com"
        abrir_url(url)
    return f"Spotify abierto buscando: {q}" if q else "Spotify abierto."


def abrir_youtube(busqueda: str = "") -> str:
    q = busqueda.strip()
    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(q)}" if q else "https://www.youtube.com"
    abrir_url(url)
    return f"YouTube abierto buscando: {q}" if q else "YouTube abierto."


def buscar_en_google(busqueda: str) -> str:
    url = f"https://www.google.com/search?q={urllib.parse.quote_plus(busqueda.strip())}"
    abrir_url(url)
    return f"Búsqueda en Google abierta para: {busqueda}"


def abrir_aplicacion_pc(nombre: str) -> str:
    mapa = {
        "chrome": "chrome",
        "notepad": "notepad",
        "bloc de notas": "notepad",
        "calc": "calc",
        "calculadora": "calc",
        "explorer": "explorer",
        "cmd": "cmd",
    }
    comando = mapa.get(nombre.lower().strip(), nombre.lower().strip())
    try:
        subprocess.Popen(["cmd", "/c", "start", "", comando])
        return f"Aplicación {nombre} ejecutada."
    except Exception as e:
        return f"No pude abrir {nombre}: {e}"


def obtener_hora_actual() -> str:
    return datetime.now().strftime("%A %d/%m/%Y, %I:%M %p")


HERRAMIENTAS = [
    abrir_spotify,
    abrir_youtube,
    buscar_en_google,
    abrir_aplicacion_pc,
    obtener_hora_actual,
]


def consultar_jarvis(texto: str) -> str:
    if not API_KEY or API_KEY == "TU_API_KEY_AQUI":
        return "Señor, falta configurar su API Key de Gemini en server.py."
    prompt = "\n".join(historial[-8:] + [f"Señor: {texto}"])
    for modelo in MODELOS_CANDIDATOS:
        try:
            resp = client.models.generate_content(
                model=modelo,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=INSTRUCCION_JARVIS,
                    temperature=0.6,
                    tools=HERRAMIENTAS,
                    automatic_function_calling=types.AutomaticFunctionCallingConfig(
                        disable=False,
                        maximum_remote_calls=4,
                    ),
                ),
            )
            txt = (resp.text or "").strip()
            if txt:
                historial.append(f"Señor: {texto}")
                historial.append(f"J.A.R.V.I.S.: {txt}")
                return txt
        except Exception:
            continue
    return "Mis disculpas, señor. Error de enlace."


@app.route("/movil")
def servir_movil():
    return send_from_directory(".", "movil_pose.html")


@app.route("/comando", methods=["POST"])
def comando():
    data = request.get_json(silent=True) or {}
    texto = (data.get("comando") or data.get("query") or "").strip()
    if not texto:
        return jsonify({"ok": False, "respuesta": "¿En qué puedo asistirle, señor?"})
    return jsonify({"ok": True, "respuesta": consultar_jarvis(texto)})


@app.route("/camara/telemetria", methods=["POST"])
def camara_telemetria():
    data = request.get_json(silent=True) or {}
    estado_cuerpo["activa"] = bool(data.get("activa", True))
    estado_cuerpo["detectado"] = bool(data.get("detectado", False))
    estado_cuerpo["visibilidad"] = round(float(data.get("visibilidad", 0.0)), 2)
    return jsonify({"ok": True})


@app.route("/camara/estado")
def camara_estado():
    return jsonify(estado_cuerpo)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
