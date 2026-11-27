import os
import tempfile
import streamlit as st
import yt_dlp

st.set_page_config(page_title="Descargador Multimedia", page_icon="🎵")
st.title("Descargador de Audio y Video (MP3 / MP4)")

url = st.text_input("Pega el enlace de YouTube aquí:")
formato = st.radio("Selecciona el formato de salida:", ["MP3 (Solo Audio)", "MP4 (Video)"])

def descargar_medio(video_url: str, es_audio: bool, carpeta_destino: str) -> str:
    plantilla_salida = os.path.join(carpeta_destino, "%(title)s.%(ext)s")
    
    if es_audio:
        opciones = {
            "format": "bestaudio/best",
            "outtmpl": plantilla_salida,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
            "quiet": True,
        }
    else:
        opciones = {
            "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "outtmpl": plantilla_salida,
            "merge_output_format": "mp4",
            "quiet": True,
        }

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
        with st.spinner("Descargando y procesando el archivo..."):
            try:
                with tempfile.TemporaryDirectory() as tmpdir:
                    ruta_archivo = descargar_medio(url, es_mp3, tmpdir)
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
