import os
import tempfile
import streamlit as st
import yt_dlp
from yt_dlp.utils import download_range_func

st.set_page_config(page_title="Descargador Multimedia", page_icon="🎬")
st.title("Descargador de Audio y Video (MP3 / MP4)")

url = st.text_input("Pega el enlace de YouTube aquí:")

col1, col2 = st.columns(2)
with col1:
    formato = st.radio("Formato de salida:", ["MP3 (Solo Audio)", "MP4 (Video)"])
with col2:
    resolucion = st.selectbox(
        "Resolución máxima (solo MP4):",
        ["1080p", "720p", "480p", "Máxima disponible"],
        disabled=formato.startswith("MP3"),
    )

recortar = st.checkbox("Recortar un fragmento específico")
tiempo_inicio = "00:00"
tiempo_fin = "00:30"

if recortar:
    c_ini, c_fin = st.columns(2)
    with c_ini:
        tiempo_inicio = st.text_input("Tiempo de inicio (MM:SS o HH:MM:SS)", value="00:00")
    with c_fin:
        tiempo_fin = st.text_input("Tiempo de fin (MM:SS o HH:MM:SS)", value="00:30")

archivo_cookies = st.file_uploader(
    "Archivo cookies.txt (opcional, útil si YouTube bloquea la IP del servidor con error 403):",
    type=["txt"],
)


def tiempo_a_segundos(tiempo_str: str) -> float:
    partes = [float(p) for p in tiempo_str.strip().split(":")]
    if len(partes) == 1:
        return partes[0]
    if len(partes) == 2:
        return partes[0] * 60 + partes[1]
    if len(partes) == 3:
        return partes[0] * 3600 + partes[1] * 60 + partes[2]
    raise ValueError("Formato de tiempo no válido. Usa SS, MM:SS o HH:MM:SS.")


def construir_selector_formato(res: str) -> str:
    if res == "Máxima disponible":
        return "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
    altura = res.replace("p", "")
    return (
        f"bestvideo[height<={altura}][ext=mp4]+bestaudio[ext=m4a]/"
        f"best[height<={altura}][ext=mp4]/best[height<={altura}]"
    )


def descargar_medio(
    video_url: str,
    es_audio: bool,
    res: str,
    carpeta_destino: str,
    rango_segundos: tuple[float, float] | None = None,
    ruta_cookies: str | None = None,
) -> str:
    plantilla_salida = os.path.join(carpeta_destino, "%(title)s.%(ext)s")

    if es_audio:
        opciones = {
            "format": "bestaudio/best",
            "outtmpl": plantilla_salida,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
            "quiet": True,
        }
    else:
        opciones = {
            "format": construir_selector_formato(res),
            "outtmpl": plantilla_salida,
            "merge_output_format": "mp4",
            "quiet": True,
        }

    if rango_segundos is not None:
        inicio_sec, fin_sec = rango_segundos
        opciones["download_ranges"] = download_range_func(None, [(inicio_sec, fin_sec)])
        opciones["force_keyframes_at_cuts"] = True

    if ruta_cookies is not None:
        opciones["cookiefile"] = ruta_cookies

    with yt_dlp.YoutubeDL(opciones) as ydl:
        info = ydl.extract_info(video_url, download=True)
        nombre_base = ydl.prepare_filename(info)
        if es_audio:
            nombre_base = os.path.splitext(nombre_base)[0] + ".mp3"
        return nombre_base


if st.button("Procesar enlace"):
    if not url.strip():
        st.warning("Por favor, introduce una URL válida.")
    else:
        es_mp3 = formato.startswith("MP3")
        rango = None

        if recortar:
            try:
                inicio_s = tiempo_a_segundos(tiempo_inicio)
                fin_s = tiempo_a_segundos(tiempo_fin)
                if fin_s <= inicio_s:
                    st.error("El tiempo de fin debe ser mayor que el tiempo de inicio.")
                    st.stop()
                rango = (inicio_s, fin_s)
            except ValueError as err:
                st.error(str(err))
                st.stop()

        with st.spinner("Descargando y procesando el archivo..."):
            try:
                with tempfile.TemporaryDirectory() as tmpdir:
                    ruta_cookies_tmp = None
                    if archivo_cookies is not None:
                        ruta_cookies_tmp = os.path.join(tmpdir, "cookies.txt")
                        with open(ruta_cookies_tmp, "wb") as f_cookies:
                            f_cookies.write(archivo_cookies.getbuffer())

                    ruta_archivo = descargar_medio(
                        url, es_mp3, resolucion, tmpdir, rango, ruta_cookies_tmp
                    )
                    nombre_archivo = os.path.basename(ruta_archivo)
                    mime_type = "audio/mpeg" if es_mp3 else "video/mp4"

                    with open(ruta_archivo, "rb") as f:
                        datos_archivo = f.read()

                    st.success(f"Listo: {nombre_archivo}")
                    st.download_button(
                        label=f"Descargar {nombre_archivo}",
                        data=datos_archivo,
                        file_name=nombre_archivo,
                        mime=mime_type,
                    )
            except Exception as e:
                st.error(f"Ocurrió un error al procesar el enlace: {e}")
