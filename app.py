"""
app.py — Buscador de Jurisprudencia
===================================
- Corte Constitucional: enlace DIRECTO al texto por número (C-641 de 2010, etc.)
- Corte Suprema: detecta automáticamente número de providencia, número de
  proceso (radicado), ID interno o tema, y dirige la búsqueda al sitio oficial.
- Consejo de Estado: búsqueda dirigida al sitio oficial.

Para arrancar: abre 'iniciar.py' y presiona el botón ▶️ de VS Code.
"""

import re
import urllib.parse
import streamlit as st

st.set_page_config(page_title="Buscador de Jurisprudencia", page_icon="⚖️", layout="centered")

# ===========================================================================
# CORTE CONSTITUCIONAL — enlace directo por número
# ===========================================================================
def parsear_constitucional(texto):
    t = texto.strip().upper()
    m = re.search(r"\b(SU|T|C|A)\s*[-\s]?\s*(\d{1,4})", t)
    if not m:
        return None
    tipo, numero = m.group(1), m.group(2)
    anio = re.search(r"(?:DE\s+|/|-)\s*(\d{4})\b", t) or re.search(r"\b(19\d{2}|20\d{2})\b", t)
    if anio:
        anio4 = anio.group(1)
    else:
        a2 = re.search(r"[/-]\s*(\d{2})\b", t)
        if not a2:
            return None
        n = int(a2.group(1))
        anio4 = ("19" if n >= 92 else "20") + a2.group(1)
    return tipo, numero, anio4, anio4[2:]


def url_constitucional(tipo, numero, anio4, anio2):
    return f"https://www.corteconstitucional.gov.co/relatoria/{anio4}/{tipo}-{numero}-{anio2}.htm".lower()


# ===========================================================================
# CORTE SUPREMA — detectar tipo de dato
# ===========================================================================
def analizar_suprema(texto):
    """Devuelve (tipo, valor). tipo ∈ {proceso, providencia, id, tema}."""
    t = texto.strip().upper()
    m_prov = re.search(r"\b(SC|SP|SL|STC|STP|AC|AL|AP|STL)\s*[-]?\s*(\d{1,5})\s*[-]?\s*(\d{4})?\b", t)
    m_proc = re.search(r"\b\d{4,5}[-\s]?\d{2}[-\s]?\d{2}[-\s]?\d{3}[-\s]?\d{4}[-\s]?\d{3,5}([-\s]?\d{2})?\b", texto)
    m_id = re.fullmatch(r"\s*\d{5,8}\s*", texto)

    if m_proc:
        return ("proceso", m_proc.group(0).strip())
    if m_prov and m_prov.group(3):
        return ("providencia", f"{m_prov.group(1)}{m_prov.group(2)}-{m_prov.group(3)}")
    if m_prov:
        return ("providencia", f"{m_prov.group(1)}{m_prov.group(2)}")
    if m_id:
        return ("id", m_id.group(0).strip())
    return ("tema", texto.strip())


# ===========================================================================
# Búsqueda dirigida al sitio oficial (robusto)
# ===========================================================================
def url_google_sitio(consulta, dominio):
    q = f'{consulta} site:{dominio}'
    return "https://www.google.com/search?q=" + urllib.parse.quote(q)


def url_busqueda_csj(consulta):
    """Busca en el sitio principal Y en el índice digital (donde están los textos)."""
    q = f'{consulta} (site:cortesuprema.gov.co OR site:ecosistemadigitalindice.cortesuprema.gov.co)'
    return "https://www.google.com/search?q=" + urllib.parse.quote(q)


def url_busqueda_csj(consulta):
    q = f'{consulta} (site:cortesuprema.gov.co OR site:ecosistemadigitalindice.cortesuprema.gov.co)'
    return "https://www.google.com/search?q=" + urllib.parse.quote(q)


def url_busqueda_ce(consulta):
    """Busca en los sitios oficiales del Consejo de Estado donde se publican los PDFs."""
    q = f'{consulta} (site:consejodeestado.gov.co OR site:samai.consejodeestado.gov.co)'
    return "https://www.google.com/search?q=" + urllib.parse.quote(q)


def analizar_consejo_estado(texto):
    """
    Detecta el tipo de dato para el Consejo de Estado.
    - radicado: número largo, con o sin guiones (ej: 66001-23-33-000-2020-00430-01
      o 11001031500020240376900)
    - expediente: número corto suelto (ej: 6145, 27836)
    - tema: texto libre
    """
    t = texto.strip()
    # radicado con guiones
    m_rad = re.search(r"\b\d{4,5}[-\s]?\d{2}[-\s]?\d{2}[-\s]?\d{3}[-\s]?\d{4}[-\s]?\d{3,5}([-\s]?\d{2})?\b", t)
    # radicado sin guiones: bloque largo de 18+ dígitos seguidos
    m_rad_largo = re.fullmatch(r"\s*\d{18,25}\s*", t)
    # expediente corto: 4-6 dígitos, nada más
    m_exp = re.fullmatch(r"\s*\(?\d{4,6}\)?\s*", t)

    if m_rad_largo:
        return ("radicado", t.strip())
    if m_rad:
        return ("radicado", m_rad.group(0).strip())
    if m_exp:
        return ("expediente", t.strip("() "))
    return ("tema", t)


DOMINIO_CSJ = "cortesuprema.gov.co"
DOMINIO_CE = "consejodeestado.gov.co"
BUSCADOR_CSJ = "https://consultajurisprudencial.ramajudicial.gov.co/WebRelatoria/csj/index.xhtml"
BUSCADOR_CE = "https://samai.consejodeestado.gov.co/TitulacionRelatoria/BuscadorProvidenciasTituladas.aspx"
BUSCADOR_CE_TRADICIONAL = "https://servicios.consejodeestado.gov.co/WebRelatoria/ce/index.xhtml"

# Placeholders y ayudas distintas según la corte
AYUDA_CORTE = {
    "Corte Constitucional": {
        "placeholder": "Ej: C-641 de 2010   ·   T-406/92   ·   SU-111 de 2020",
        "ayuda": "Escriba el **número de la sentencia**. Lo lleva directo al texto. "
                 "Funciona con T, C, SU o A. Ejemplos: `C-641 de 2010`, `T-406/92`.",
    },
    "Corte Suprema de Justicia": {
        "placeholder": "Ej: SC4280-2020   ·   STC1234-2023   ·   SL520-2025",
        "ayuda": "Use el **número de providencia** (lo más confiable). Formato: letras de sala "
                 "+ número + año. Ejemplos: `SC4280-2020`, `STC1234-2023`. "
                 "También puede buscar por palabra clave.",
    },
    "Consejo de Estado": {
        "placeholder": "Ej: 6145   ·   11001031500020240376900   ·   responsabilidad médica",
        "ayuda": "Busque por **expediente/interno** (ej: `6145`), **radicado** "
                 "(ej: `11001031500020240376900`) o **tema**. Ojo: el Consejo de Estado tiene "
                 "dos buscadores oficiales según la fecha (antes o después de dic-2021); abajo elige el correcto.",
    },
}

# ===========================================================================
# INTERFAZ
# ===========================================================================
st.title("⚖️ Buscador de Jurisprudencia")
st.caption("Seleccione la corte y busque. La herramienta lo lleva al documento.")

corte = st.radio(
    "Corporación",
    ["Corte Constitucional", "Corte Suprema de Justicia", "Consejo de Estado"],
    horizontal=True,
)

# Ayuda específica de la corte seleccionada
st.info(AYUDA_CORTE[corte]["ayuda"])

consulta = st.text_input(
    "Búsqueda",
    placeholder=AYUDA_CORTE[corte]["placeholder"],
)

st.divider()

if not consulta:
    st.stop()

# ---------------------------- CONSTITUCIONAL -------------------------------
if corte == "Corte Constitucional":
    datos = parsear_constitucional(consulta)
    if datos:
        tipo, numero, anio4, anio2 = datos
        url = url_constitucional(tipo, numero, anio4, anio2)
        st.success(f"Sentencia identificada: **{tipo}-{numero} de {anio4}**")
        st.link_button("📄 Abrir el texto de la sentencia", url, use_container_width=True, type="primary")
        st.caption("Enlace directo al documento oficial.")
        st.divider()
        st.write("¿No abrió? Respaldo:")
        st.link_button("🔎 Buscar en el sitio oficial",
                       url_google_sitio(f"{tipo}-{numero} {anio4}", "corteconstitucional.gov.co/relatoria"),
                       use_container_width=True)
    else:
        st.warning("No reconocí un número. Lo busco como tema:")
        st.link_button("🔎 Buscar este tema",
                       url_google_sitio(consulta, "corteconstitucional.gov.co/relatoria"),
                       use_container_width=True, type="primary")

# ------------------------------- SUPREMA -----------------------------------
elif corte == "Corte Suprema de Justicia":
    tipo, valor = analizar_suprema(consulta)

    etiquetas = {
        "providencia": "Número de providencia",
        "proceso": "Número de proceso (radicado)",
        "id": "ID interno",
        "tema": "Tema / palabra clave",
    }
    st.success(f"Detectado: **{etiquetas[tipo]}** → `{valor}`")

    if tipo == "id":
        # El ID NO existe fuera del buscador oficial. No tiene sentido mandarlo a Google.
        st.warning(
            "El **ID interno** es un número privado del buscador de la Corte Suprema "
            "y no aparece en internet. Para usarlo, ábralo en el buscador oficial y "
            "péguelo en el campo de búsqueda de ese sistema."
        )
        st.link_button("🏛️ Abrir buscador oficial (pegue el ID allí)",
                       BUSCADOR_CSJ, use_container_width=True, type="primary")
    else:
        # Radicado, providencia y tema SÍ funcionan por búsqueda dirigida.
        st.link_button("🔎 Buscar (texto completo en sitios oficiales)",
                       url_busqueda_csj(valor),
                       use_container_width=True, type="primary")
        if tipo == "proceso":
            st.caption("Busca el radicado en el sitio oficial y en el índice digital de sentencias.")
        elif tipo == "providencia":
            st.caption("Busca el número de providencia en los documentos oficiales.")
        else:
            st.caption("Busca la palabra clave en el texto de las sentencias oficiales.")
        st.divider()
        st.write("¿Prefiere filtros avanzados (sala, ponente, fecha)?")
        st.link_button("🏛️ Abrir buscador oficial", BUSCADOR_CSJ, use_container_width=True)

# --------------------------- CONSEJO DE ESTADO -----------------------------
else:
    tipo, valor = analizar_consejo_estado(consulta)

    etiquetas = {
        "radicado": "Número de radicado",
        "expediente": "Número de expediente / interno",
        "tema": "Tema / palabra clave",
    }
    st.success(f"Detectado: **{etiquetas[tipo]}** → `{valor}`")

    # Búsqueda dirigida (funciona para cualquier época, busca el PDF publicado)
    st.link_button("🔎 Buscar (texto completo en sitios oficiales)",
                   url_busqueda_ce(valor),
                   use_container_width=True, type="primary")
    st.caption("Busca en los documentos publicados del Consejo de Estado, de cualquier año.")

    st.divider()

    # Selector de época -> manda al buscador oficial correcto
    st.write("**¿De qué época es la providencia?** Cada buscador oficial cubre un período distinto:")
    epoca = st.radio(
        "Período",
        ["Desde diciembre de 2021 (Mi Relatoría)", "Antes de diciembre de 2021 (Tradicional)"],
        label_visibility="collapsed",
    )

    if epoca.startswith("Desde"):
        st.link_button("🏛️ Abrir Mi Relatoría (SAMAI)", BUSCADOR_CE, use_container_width=True)
        st.caption("Providencias proferidas desde el 1 de diciembre de 2021 a la fecha.")
    else:
        st.link_button("🏛️ Abrir Buscador Tradicional", BUSCADOR_CE_TRADICIONAL, use_container_width=True)
        st.caption("Providencias proferidas hasta el 30 de noviembre de 2021.")