# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Giggio Guido
# ==============================================================================
# 1. IMPORTAÇÕES E CONFIGURAÇÕES INICIAIS
# ==============================================================================
import os
import re
import sys
import json
import time
import shutil
import hashlib
import logging
import sqlite3
import threading
import subprocess
import urllib.request
from io import BytesIO
from urllib.parse import urljoin
from datetime import datetime, timedelta
from logging.handlers import RotatingFileHandler

from types import SimpleNamespace
from pathlib import Path
import zipfile
import tempfile
import queue
import pyperclip
from PIL import Image
from bs4 import BeautifulSoup

# PyQt6 (deve ser importado antes de qfluentwidgets)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize, QTimer, QObject
from PyQt6.QtGui import QPixmap, QImage, QAction, QFont, QKeySequence, QShortcut, QColor, QPalette
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidgetItem, QMenu, QScrollArea, QSizePolicy,
    QInputDialog, QFileDialog, QTableWidget, QTableWidgetItem,
    QHeaderView, QTreeWidget, QTreeWidgetItem, QStackedWidget,
    QListWidget, QDialog, QDialogButtonBox
)

# QtMultimedia (para o visualizador de vídeo interno)
try:
    from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
    from PyQt6.QtMultimediaWidgets import QVideoWidget
    from PyQt6.QtCore import QUrl
    QTMULTIMEDIA_DISPONIVEL = True
except ImportError:
    QTMULTIMEDIA_DISPONIVEL = False
    print("[AVISO] PyQt6.QtMultimedia não disponível. Player de vídeo interno desativado.")

# Fluent Widgets
from qfluentwidgets import (
    FluentIcon, setTheme, Theme, setThemeColor,
    FluentWindow, NavigationItemPosition,
    MessageBox, InfoBar, InfoBarPosition,
    TitleLabel, SubtitleLabel, BodyLabel, StrongBodyLabel, CaptionLabel,
    LineEdit, PrimaryPushButton, PushButton, TabWidget,
    CheckBox, ListWidget, ProgressBar, FlowLayout, CardWidget,
    IconWidget, ToggleButton, ComboBox, TextEdit, MessageBoxBase,
    TransparentToolButton, isDarkTheme, ToolButton, TableWidget, Slider
)

#==============================================================================
#2. CONSTANTES, TEMA E CONFIGURAÇÕES PADRÃO
#==============================================================================
VERSAO = "1.0.0 Portable Edition"

# Paleta de Cores
BG_MAIN      = "#0f172a"
BG_CARD      = "#1e293b"
BG_INPUT     = "#334155"
TEXT_LIGHT   = "#f8fafc"
TEXT_MUTED   = "#94a3b8"
ACCENT_BLUE  = "#2563eb"
ACCENT_GREEN = "#10b981"
ACCENT_RED   = "#ef4444"
FLUENT_BARRA       = "#202020"   # barras (status, controles do player, ferramentas)
FLUENT_PAINEL      = "#2b2b2b"   # menus e painéis flutuantes
FLUENT_CABECALHO   = "#333333"   # cabeçalhos de painel
FLUENT_HOVER       = "#3a3a3a"   # item sob o mouse
FLUENT_BORDA       = "#454545"   # bordas finas
FLUENT_TEXTO       = "#ffffff"   # texto principal
FLUENT_TEXTO_SUAVE = "#a8a8a8"   # texto secundário
FLUENT_FUNDO       = "#202020"   # fundo escuro padrão do tema (visualizador de fotos etc.)

THUMB_W, THUMB_H = 144, 81

IDIOMAS_DISPONIVEIS = {
    "pt": "Português (Brasil)",
    "en": "English",
    "es": "Español",
}

TRADUCOES = {
    "pt": {
        "app_titulo": "Guido Downloader",
        "splash_atualizando": "Atualizando biblioteca...",
        "splash_inicializando": "Inicializando...",
        "splash_pronta": "Biblioteca pronta • {total} mídias (+{novos} novas, -{removidos} removidas)",
        "idioma_modal_titulo": "Escolha seu idioma",
        "idioma_modal_subtitulo": "Selecione o idioma do aplicativo. Você poderá alterá-lo depois em Preferências.",
        "idioma_modal_confirmar": "Confirmar",
        "idioma_label": "Idioma:",
        "pref_titulo": "Preferências",
        "pref_salvar": "Salvar",
        "pref_cancelar": "Cancelar",
        "pref_pasta_principal": "Pasta principal de downloads:",
        "pref_pasta_extra": "Pasta raiz adicional da biblioteca (opcional):",
        "pref_sem_pasta_extra": "(nenhuma)",
        "pref_escolher": "Escolher...",
        "pref_remover": "Remover",
        "pref_dica_extra": "A pasta adicional aparece como um card na raiz da Biblioteca, junto com a pasta principal.",
        "pref_qualidade": "Qualidade padrão:",
        "pref_opcoes": "Opções:",
        "pref_clipboard": "Detectar links copiados automaticamente",
        "pref_ocultos": "Mostrar arquivos ocultos em todas as pastas",
        "pref_meta_concluidos": "Manter thumbnail e metadados na aba Concluídos",
        "pref_preview_hover": "Pré-visualizar vídeos ao passar o mouse no Dashboard",
        "pref_ver_logs": "Ver Logs do Sistema",
        "pref_salvo_titulo": "Sucesso",
        "pref_salvo_msg": "Preferências salvas com sucesso!",
    },
    "en": {
        "app_titulo": "Guido Downloader",
        "splash_atualizando": "Updating library...",
        "splash_inicializando": "Initializing...",
        "splash_pronta": "Library ready • {total} items (+{novos} new, -{removidos} removed)",
        "idioma_modal_titulo": "Choose your language",
        "idioma_modal_subtitulo": "Select the application language. You can change it later in Preferences.",
        "idioma_modal_confirmar": "Confirm",
        "idioma_label": "Language:",
        "pref_titulo": "Preferences",
        "pref_salvar": "Save",
        "pref_cancelar": "Cancel",
        "pref_pasta_principal": "Main downloads folder:",
        "pref_pasta_extra": "Additional library root folder (optional):",
        "pref_sem_pasta_extra": "(none)",
        "pref_escolher": "Browse...",
        "pref_remover": "Remove",
        "pref_dica_extra": "The additional folder appears as a card at the root of the Library, alongside the main folder.",
        "pref_qualidade": "Default quality:",
        "pref_opcoes": "Options:",
        "pref_clipboard": "Detect copied links automatically",
        "pref_ocultos": "Show hidden files in all folders",
        "pref_meta_concluidos": "Keep thumbnail and metadata in Completed tab",
        "pref_preview_hover": "Preview videos on hover in Dashboard",
        "pref_ver_logs": "View System Logs",
        "pref_salvo_titulo": "Success",
        "pref_salvo_msg": "Preferences saved successfully!",
    },
    "es": {
        "app_titulo": "Guido Downloader",
        "splash_atualizando": "Actualizando biblioteca...",
        "splash_inicializando": "Inicializando...",
        "splash_pronta": "Biblioteca lista • {total} elementos (+{novos} nuevos, -{removidos} eliminados)",
        "idioma_modal_titulo": "Elige tu idioma",
        "idioma_modal_subtitulo": "Selecciona el idioma de la aplicación. Podrás cambiarlo después en Preferencias.",
        "idioma_modal_confirmar": "Confirmar",
        "idioma_label": "Idioma:",
        "pref_titulo": "Preferencias",
        "pref_salvar": "Guardar",
        "pref_cancelar": "Cancelar",
        "pref_pasta_principal": "Carpeta principal de descargas:",
        "pref_pasta_extra": "Carpeta raíz adicional de la biblioteca (opcional):",
        "pref_sem_pasta_extra": "(ninguna)",
        "pref_escolher": "Elegir...",
        "pref_remover": "Quitar",
        "pref_dica_extra": "La carpeta adicional aparece como una tarjeta en la raíz de la Biblioteca, junto a la principal.",
        "pref_qualidade": "Calidad predeterminada:",
        "pref_opcoes": "Opciones:",
        "pref_clipboard": "Detectar enlaces copiados automáticamente",
        "pref_ocultos": "Mostrar archivos ocultos en todas las carpetas",
        "pref_meta_concluidos": "Mantener miniatura y metadatos en la pestaña Completados",
        "pref_preview_hover": "Previsualizar videos al pasar el cursor en el Dashboard",
        "pref_ver_logs": "Ver registros del sistema",
        "pref_salvo_titulo": "Éxito",
        "pref_salvo_msg": "¡Preferencias guardadas con éxito!",
    },
}


def obter_idioma(config=None):
    cfg = config if isinstance(config, dict) else {}
    codigo = (cfg.get("idioma") or "pt").strip().lower()
    return codigo if codigo in TRADUCOES else "pt"


def t(chave, config=None, **kwargs):
    codigo = obter_idioma(config)
    texto = TRADUCOES.get(codigo, TRADUCOES["pt"]).get(
        chave, TRADUCOES["pt"].get(chave, chave)
    )
    if kwargs:
        try:
            return texto.format(**kwargs)
        except Exception:
            return texto
    return texto


# UI catalog: stable Portuguese source strings, independent of stored data.
_UI_CATALOG = {'Biblioteca': ('Library', 'Biblioteca'), 'Pesquisa': ('Search', 'Búsqueda'), 'Lixeira': ('Trash', 'Papelera'), 'Visualizador': ('Viewer', 'Visor'), 'Preferências': ('Preferences', 'Preferencias'), 'Sobre': ('About', 'Acerca de'), 'Buscar': ('Search', 'Buscar'), 'Buscar na biblioteca...': ('Search library...', 'Buscar en la biblioteca...'), 'Salvar': ('Save', 'Guardar'), 'Cancelar': ('Cancel', 'Cancelar'), 'Confirmar': ('Confirm', 'Confirmar'), 'Fechar': ('Close', 'Cerrar'), 'Adicionar': ('Add', 'Añadir'), 'Adicionar Torrent': ('Add torrent', 'Añadir torrent'), 'Adicionar download': ('Add download', 'Añadir descarga'), 'Atualizar': ('Refresh', 'Actualizar'), 'Atualizar Estatísticas': ('Refresh statistics', 'Actualizar estadísticas'), 'Atalhos rápidos': ('Quick shortcuts', 'Accesos rápidos'), 'Abrir Pasta de Downloads': ('Open downloads folder', 'Abrir carpeta de descargas'), 'Ir para Downloads': ('Go to downloads', 'Ir a descargas'), 'Downloads': ('Downloads', 'Descargas'), 'Download': ('Download', 'Descarga'), 'Últimos downloads': ('Recent downloads', 'Descargas recientes'), 'Visão geral da sua biblioteca e do seu disco.': ('Overview of your library and disk.', 'Resumen de tu biblioteca y disco.'), 'Uso do disco (pasta de downloads)': ('Disk usage (downloads folder)', 'Uso del disco (carpeta de descargas)'), 'Sugestão de imagem': ('Suggested image', 'Imagen sugerida'), 'Sugestão de vídeo': ('Suggested video', 'Video sugerido'), 'Nenhum vídeo na biblioteca': ('No videos in library', 'No hay videos en la biblioteca'), 'Nenhuma imagem na biblioteca': ('No images in library', 'No hay imágenes en la biblioteca'), 'Nenhum download ainda.': ('No downloads yet.', 'Aún no hay descargas.'), '🎲 Outra sugestão': ('🎲 Another suggestion', '🎲 Otra sugerencia'), '📥 Fila': ('📥 Queue', '📥 Cola'), '✅ Concluídos': ('✅ Completed', '✅ Completados'), 'Sistema pronto': ('System ready', 'Sistema listo'), 'Logs do Sistema': ('System logs', 'Registros del sistema'), 'Ver Logs': ('View logs', 'Ver registros'), 'Limpar Logs': ('Clear logs', 'Borrar registros'), 'Limpar': ('Clear', 'Limpiar'), 'Configurações': ('Settings', 'Configuración'), 'Filtros': ('Filters', 'Filtros'), 'Filtros de Tags': ('Tag filters', 'Filtros de etiquetas'), 'Editar Tags': ('Edit tags', 'Editar etiquetas'), 'Aplicar': ('Apply', 'Aplicar'), 'Aplicar Filtro': ('Apply filter', 'Aplicar filtro'), 'Propriedades': ('Properties', 'Propiedades'), 'Renomear': ('Rename', 'Renombrar'), 'Voltar': ('Back', 'Volver'), 'Voltar (Esc)': ('Back (Esc)', 'Volver (Esc)'), 'Voltar para a pasta anterior': ('Back to previous folder', 'Volver a la carpeta anterior'), 'Voltar para a seleção de pastas raiz': ('Back to root folders', 'Volver a carpetas raíz'), 'Voltar para a tela de pesquisa': ('Back to search', 'Volver a búsqueda'), 'Pastas': ('Folders', 'Carpetas'), 'Pasta não encontrada': ('Folder not found', 'Carpeta no encontrada'), 'Escolher pasta': ('Choose folder', 'Elegir carpeta'), 'Escolher pasta de destino': ('Choose destination folder', 'Elegir carpeta de destino'), 'Salvar em:': ('Save to:', 'Guardar en:'), 'Nome:': ('Name:', 'Nombre:'), 'Modo:': ('Mode:', 'Modo:'), 'Ordenar por:': ('Sort by:', 'Ordenar por:'), 'Período:': ('Period:', 'Período:'), 'Tags mais populares': ('Most popular tags', 'Etiquetas más populares'), 'Vistos recentemente': ('Recently viewed', 'Vistos recientemente'), 'Nenhuma tag cadastrada ainda.': ('No tags yet.', 'Aún no hay etiquetas.'), 'Nenhum item recente encontrado.': ('No recent items found.', 'No se encontraron elementos recientes.'), 'Digite o nome da mídia ou tag para pesquisar...': ('Enter a media name or tag to search...', 'Introduce un nombre o etiqueta para buscar...'), 'Busque por nome ou tag, explore populares ou abra itens recentes.': ('Search by name or tag, explore popular tags or open recent items.', 'Busca por nombre o etiqueta, explora etiquetas populares o abre elementos recientes.'), 'Restaurar selecionado': ('Restore selected', 'Restaurar selección'), 'Excluir permanentemente': ('Delete permanently', 'Eliminar permanentemente'), 'Itens excluídos recentemente. Serão apagados permanentemente ao fechar o app.': ('Recently deleted items. Permanently deleted when the app closes.', 'Elementos eliminados recientemente. Se borrarán al cerrar la aplicación.'), '0 itens na lixeira': ('0 items in trash', '0 elementos en papelera'), '0 itens na fila • 0 selecionados': ('0 queued • 0 selected', '0 en cola • 0 seleccionados'), '0 finalizados': ('0 completed', '0 completados'), 'Colar da área de transferência': ('Paste from clipboard', 'Pegar del portapapeles'), 'Cole a URL, link magnet:? ou caminho de .torrent aqui...': ('Paste URL, magnet link or .torrent path here...', 'Pega URL, enlace magnet o ruta .torrent aquí...'), 'Selecionar arquivo .torrent': ('Select .torrent file', 'Seleccionar archivo .torrent'), 'Link, magnet ou arquivo .torrent:': ('Link, magnet or .torrent file:', 'Enlace, magnet o archivo .torrent:'), 'BAIXAR': ('DOWNLOAD', 'DESCARGAR'), 'ABRIR': ('OPEN', 'ABRIR'), 'Aguardando metadados...': ('Waiting for metadata...', 'Esperando metadatos...'), 'Calculando...': ('Calculating...', 'Calculando...'), 'Atualizando biblioteca...': ('Updating library...', 'Actualizando biblioteca...'), 'Anterior (←)': ('Previous (←)', 'Anterior (←)'), 'Próximo (→)': ('Next (→)', 'Siguiente (→)'), 'Tela cheia (F)': ('Fullscreen (F)', 'Pantalla completa (F)'), 'Rotacionar 90°': ('Rotate 90°', 'Girar 90°'), 'Marcar como favorito': ('Mark as favorite', 'Marcar como favorito'), 'Alterar': ('Change', 'Cambiar'), 'Usar TAGs': ('Use tags', 'Usar etiquetas'), 'Tema:': ('Theme:', 'Tema:'), 'Claro': ('Light', 'Claro'), 'Escuro': ('Dark', 'Oscuro'), 'Reinicie o aplicativo para aplicar o idioma e o tema.': ('Restart the application to apply language and theme.', 'Reinicia la aplicación para aplicar el idioma y el tema.'), 'Erro': ('Error', 'Error'), 'Sucesso': ('Success', 'Éxito'), 'Aviso': ('Warning', 'Aviso'), 'Nome': ('Name', 'Nombre'), 'Tamanho': ('Size', 'Tamaño'), 'Qualquer período': ('Any period', 'Cualquier período'), 'Últimas 24 horas': ('Last 24 hours', 'Últimas 24 horas'), 'Última semana': ('Last week', 'Última semana'), 'Último mês': ('Last month', 'Último mes'), 'Melhor': ('Best', 'Mejor')}
_UI_CATALOG.update({'Arquivo': ('File', 'Archivo'), 'Navegação': ('Navigation', 'Navegación'), 'Abrir com…': ('Open with…', 'Abrir con…'), 'Imprimir…': ('Print…', 'Imprimir…'), 'Abrir local do arquivo…': ('Open file location…', 'Abrir ubicación del archivo…'), 'Renomear…': ('Rename…', 'Renombrar…'), 'TAGs…': ('Tags…', 'Etiquetas…'), 'Propriedades do arquivo': ('File properties', 'Propiedades del archivo'), 'Ver próximo arquivo': ('Next file', 'Archivo siguiente'), 'Ver arquivo anterior': ('Previous file', 'Archivo anterior'), 'Ir para…': ('Go to…', 'Ir a…'), 'Ir para o primeiro arquivo': ('First file', 'Primer archivo'), 'Ir para o último arquivo': ('Last file', 'Último archivo'), 'Ocultos: ligado': ('Hidden: on', 'Ocultos: activado'), 'Ocultos: desligado': ('Hidden: off', 'Ocultos: desactivado'), 'Nova Pasta': ('New folder', 'Nueva carpeta'), 'Nova pasta': ('New folder', 'Nueva carpeta'), 'Nome da nova pasta:': ('New folder name:', 'Nombre de la nueva carpeta:'), 'Criar': ('Create', 'Crear'), 'Vídeos': ('Videos', 'Videos'), 'Fotos': ('Photos', 'Fotos'), 'Abrir Pasta': ('Open folder', 'Abrir carpeta'), '📂 Abrir Pasta': ('📂 Open folder', '📂 Abrir carpeta'), '▶ Abrir Pasta': ('▶ Open folder', '▶ Abrir carpeta'), 'Explorar': ('Browse', 'Explorar'), '📂 Explorar': ('📂 Browse', '📂 Explorar'), 'Copiar': ('Copy', 'Copiar'), '📋 Copiar': ('📋 Copy', '📋 Copiar'), 'Recortar': ('Cut', 'Cortar'), '✂️ Recortar': ('✂️ Cut', '✂️ Cortar'), 'Renomear': ('Rename', 'Renombrar'), '✏️ Renomear': ('✏️ Rename', '✏️ Renombrar'), 'Renomear (bloqueado)': ('Rename (locked)', 'Renombrar (bloqueado)'), '✏️ Renomear (bloqueado)': ('✏️ Rename (locked)', '✏️ Renombrar (bloqueado)'), 'Tags': ('Tags', 'Etiquetas'), '🏷️ Tags': ('🏷️ Tags', '🏷️ Etiquetas'), 'Revelar Pasta': ('Show folder', 'Mostrar carpeta'), '👁️ Revelar Pasta': ('👁️ Show folder', '👁️ Mostrar carpeta'), 'Ocultar Pasta': ('Hide folder', 'Ocultar carpeta'), '🙈 Ocultar Pasta': ('🙈 Hide folder', '🙈 Ocultar carpeta'), 'Propriedades': ('Properties', 'Propiedades'), 'ℹ️ Propriedades': ('ℹ️ Properties', 'ℹ️ Propiedades'), 'Excluir': ('Delete', 'Eliminar'), '🗑️ Excluir': ('🗑️ Delete', '🗑️ Eliminar'), 'Excluir (bloqueado)': ('Delete (locked)', 'Eliminar (bloqueado)'), '🗑️ Excluir (bloqueado)': ('🗑️ Delete (locked)', '🗑️ Eliminar (bloqueado)'), 'Abrir Mídia': ('Open media', 'Abrir multimedia'), '▶ Abrir Mídia': ('▶ Open media', '▶ Abrir multimedia'), 'Abrir Pasta do Arquivo': ('Open file folder', 'Abrir carpeta del archivo'), '📂 Abrir Pasta do Arquivo': ('📂 Open file folder', '📂 Abrir carpeta del archivo'), 'Revelar': ('Show', 'Mostrar'), '👁️ Revelar': ('👁️ Show', '👁️ Mostrar'), 'Ocultar': ('Hide', 'Ocultar'), '🙈 Ocultar': ('🙈 Hide', '🙈 Ocultar'), 'Nova Pasta aqui': ('New folder here', 'Nueva carpeta aquí'), '📁 Nova Pasta aqui': ('📁 New folder here', '📁 Nueva carpeta aquí'), 'Atualizar': ('Refresh', 'Actualizar'), '🔄 Atualizar': ('🔄 Refresh', '🔄 Actualizar'), 'Propriedades da pasta atual': ('Current folder properties', 'Propiedades de la carpeta actual'), 'ℹ️ Propriedades da pasta atual': ('ℹ️ Current folder properties', 'ℹ️ Propiedades de la carpeta actual'), 'Tags da pasta atual': ('Current folder tags', 'Etiquetas de la carpeta actual'), '🏷️ Tags da pasta atual': ('🏷️ Current folder tags', '🏷️ Etiquetas de la carpeta actual'), 'Revelar esta pasta': ('Show this folder', 'Mostrar esta carpeta'), '👁️ Revelar esta pasta': ('👁️ Show this folder', '👁️ Mostrar esta carpeta'), 'Ocultar esta pasta': ('Hide this folder', 'Ocultar esta carpeta'), '🙈 Ocultar esta pasta': ('🙈 Hide this folder', '🙈 Ocultar esta carpeta'), 'Abrir': ('Open', 'Abrir'), '▶ Abrir': ('▶ Open', '▶ Abrir'), 'Excluir da lista': ('Remove from list', 'Quitar de la lista'), '🗑️ Excluir da lista': ('🗑️ Remove from list', '🗑️ Quitar de la lista'), 'Limpar tudo': ('Clear all', 'Limpiar todo'), '🧹 Limpar tudo': ('🧹 Clear all', '🧹 Limpiar todo'), 'Limpar concluídos': ('Clear completed', 'Limpiar completados'), '✅ Limpar concluídos': ('✅ Clear completed', '✅ Limpiar completados'), 'Limpar falhas': ('Clear failed', 'Limpiar fallidos'), '❌ Limpar falhas': ('❌ Clear failed', '❌ Limpiar fallidos'), 'Tirar da fila': ('Remove from queue', 'Quitar de la cola'), '❌ Tirar da fila': ('❌ Remove from queue', '❌ Quitar de la cola'), 'Escolher pasta de destino...': ('Choose destination folder...', 'Elegir carpeta de destino...'), '📂 Escolher pasta de destino...': ('📂 Choose destination folder...', '📂 Elegir carpeta de destino...'), 'Adicionar tags...': ('Add tags...', 'Añadir etiquetas...'), '🏷️ Adicionar tags...': ('🏷️ Add tags...', '🏷️ Añadir etiquetas...')})
_UI_LANGUAGE = "pt"

_UI_CATALOG.update({"Aparência": ("Appearance", "Apariencia"), "Geral": ("General", "General"), "Seu gerenciador de mídia portable.": ("Your portable media manager.", "Tu gestor multimedia portátil."), "Não foi possível carregar o changelog.": ("Could not load changelog.", "No se pudo cargar el historial.")})

def ui(text):
    pair = _UI_CATALOG.get(text)
    return pair[0 if _UI_LANGUAGE == "en" else 1] if pair and _UI_LANGUAGE in ("en", "es") else text

def estilo_tema(css):
    if not isDarkTheme():
        mapa = {"#0f172a":"#f1f5f9", "#1e293b":"#ffffff", "#334155":"#e2e8f0", "#f8fafc":"#172033", "#94a3b8":"#475569"}
        css = re.sub("|".join(mapa), lambda m: mapa[m.group(0)], css, flags=0)
    return css

_DARK_PALETTE = {k: globals()[k] for k in ['BG_MAIN', 'BG_CARD', 'BG_INPUT', 'TEXT_LIGHT', 'TEXT_MUTED', 'FLUENT_BARRA', 'FLUENT_PAINEL', 'FLUENT_CABECALHO', 'FLUENT_HOVER', 'FLUENT_BORDA', 'FLUENT_TEXTO', 'FLUENT_TEXTO_SUAVE', 'FLUENT_FUNDO']}

def configurar_aparencia(config):
    global _UI_LANGUAGE
    _UI_LANGUAGE = obter_idioma(config)
    light = config.get("tema") == "light"
    globals().update(_DARK_PALETTE)
    if light:
        globals().update(BG_MAIN="#f1f5f9", BG_CARD="#ffffff", BG_INPUT="#e2e8f0", TEXT_LIGHT="#172033", TEXT_MUTED="#475569", FLUENT_BARRA="#f1f5f9", FLUENT_PAINEL="#ffffff", FLUENT_CABECALHO="#e2e8f0", FLUENT_HOVER="#dbeafe", FLUENT_BORDA="#cbd5e1", FLUENT_TEXTO="#172033", FLUENT_TEXTO_SUAVE="#475569", FLUENT_FUNDO="#f1f5f9")
    setTheme(Theme.LIGHT if light else Theme.DARK)
    app = QApplication.instance()
    if app:
        pal = app.palette()
        for role, color in ((QPalette.ColorRole.WindowText, FLUENT_TEXTO), (QPalette.ColorRole.Text, FLUENT_TEXTO), (QPalette.ColorRole.ButtonText, FLUENT_TEXTO), (QPalette.ColorRole.Window, FLUENT_FUNDO), (QPalette.ColorRole.Base, FLUENT_PAINEL), (QPalette.ColorRole.Button, FLUENT_PAINEL)):
            pal.setColor(role, QColor(color))
        app.setPalette(pal)

CONFIG_PADRAO = {
    "tema":                          "dark",
    "idioma":                        "pt",
    "idioma_definido":               False,
    "qualidade":                     "Melhor",
    "playlist":                      False,
    "pasta_downloads":               "",          # vazio = usa pasta_downloads_padrao()
    "pasta_biblioteca_extra":        "",          # segunda raiz opcional da biblioteca
    "mostrar_ocultos_global":        False,
    "manter_metadados_concluidos":   True,
    "monitorar_clipboard":           True,
    "pular_dialogo_torrent":         False,
    "preview_hover_video":           True,         # pré-visualização de vídeo ao passar o mouse
    "intervalo_slideshow_seg":       5,            # intervalo padrão do slideshow de fotos
}


#==============================================================================
#3. FUNÇÕES AUXILIARES GLOBAIS E SISTEMA DE ARQUIVOS
#==============================================================================
def _exec_sem_modalidade(self):
    """Substitui o exec() dos diálogos MessageBoxBase/MessageBox do qfluentwidgets.

    O exec() padrão usa modalidade de aplicação do Qt, que neste app deixava a
    janela principal (e o próprio diálogo, que é filho dela) desabilitada no
    Windows: os cliques/Esc davam só o som de bloqueio. Aqui o diálogo é exibido
    com show() e o código espera o fechamento com um QEventLoop local, então
    todo trecho existente "if dialog.exec(): ..." continua funcionando igual.
    """
    from PyQt6.QtCore import QEventLoop

    loop = QEventLoop()
    self.finished.connect(loop.quit)
    self.destroyed.connect(loop.quit)
    self.setResult(0)
    self.show()
    loop.exec()
    return self.result()


for _classe_dialogo in (MessageBoxBase, MessageBox):
    _classe_dialogo.exec = _exec_sem_modalidade

def cor_texto_principal():
    return TEXT_LIGHT if isDarkTheme() else "#1e293b"

def cor_texto_secundaria():
    return TEXT_MUTED if isDarkTheme() else "#64748b"

def aplicar_tema_label(label, secundaria=False):
    cor = cor_texto_secundaria() if secundaria else cor_texto_principal()
    label.setProperty("guido_texto_secundario", secundaria)
    label.setStyleSheet(f"color: {cor};")

def pasta_aplicativo():
    """Retorna o diretório base do app (pasta do .exe no modo portable, ou do .py em dev)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))

def pasta_downloads_padrao():
    """Retorna a pasta Downloads padrão do modo portable: <pasta_app>/Downloads.
    Cria a pasta se não existir."""
    base = pasta_aplicativo()
    p = os.path.join(base, "Downloads")
    try:
        os.makedirs(p, exist_ok=True)
    except Exception:
        pass
    return p

def resolver_pasta_config(valor_config, fallback_abs=None):
    """Normaliza um valor de pasta vindo da config:
       - Se vazio/None → retorna fallback_abs (ou pasta_downloads_padrao())
       - Se relativo → resolve em relação a pasta_aplicativo()
       - Se absoluto → retorna como está
    Sempre retorna caminho absoluto normalizado."""
    if not valor_config:
        return fallback_abs or pasta_downloads_padrao()
    if os.path.isabs(valor_config):
        return os.path.normpath(valor_config)
    return os.path.normpath(os.path.join(pasta_aplicativo(), valor_config))

def pastas_raiz_biblioteca(config):
    """Retorna a lista de pastas raiz da biblioteca (principal + extra, se houver).
    A ordem é: [principal, extra]. A extra só entra se for válida e diferente da principal."""
    principal = resolver_pasta_config(config.get("pasta_downloads", ""))
    extra_raw = (config.get("pasta_biblioteca_extra") or "").strip()
    raizes = [principal]
    if extra_raw:
        extra = resolver_pasta_config(extra_raw)
        # evita duplicatas e sub/superpastas
        p_norm = os.path.normcase(principal)
        e_norm = os.path.normcase(extra)
        if e_norm and e_norm != p_norm \
                and not e_norm.startswith(p_norm + os.sep) \
                and not p_norm.startswith(e_norm + os.sep):
            raizes.append(extra)
    return raizes

def criar_estrutura():
    """Cria a estrutura mínima de pastas necessária ao app.
    A pasta 'Downloads' é criada dentro da pasta do app (modo portable).
    As antigas 'Biblioteca/Videos' e 'Biblioteca/Fotos' NÃO são mais criadas."""
    base = pasta_aplicativo()
    pastas = [
        "Downloads",
        "Logs",
        "Data",
        "Data/Thumbs",
        "Temp",
        "Temp/Lixeira",
        "ffmpeg",
    ]
    for pasta in pastas:
        try:
            os.makedirs(os.path.join(base, pasta), exist_ok=True)
        except Exception:
            pass

def caminho_config():
    return os.path.join(pasta_aplicativo(), "Data", "config.json")

def _migrar_config_antiga(cfg):
    """Migra configs da v2.10.4 (ou anteriores) para o formato da v2.10.5.
    - 'pasta_downloads' relativo/vazio → vira vazio (usa pasta_downloads_padrao)
    - Garante presença de todas as chaves novas."""
    mudou = False

    # Normaliza pasta_downloads antiga
    pd = cfg.get("pasta_downloads", "")
    if isinstance(pd, str):
        pd_stripped = pd.strip()
        # Se era "Downloads", "Biblioteca/...", vazio, ou caminho relativo antigo → zera
        lower = pd_stripped.lower().replace("/", "\\")
        if (not pd_stripped
                or lower == "downloads"
                or lower.startswith("biblioteca\\")
                or lower.startswith("biblioteca/")
                or (not os.path.isabs(pd_stripped) and pd_stripped)):
            cfg["pasta_downloads"] = ""
            mudou = True

    # Garante chaves novas
    for k, v in CONFIG_PADRAO.items():
        if k not in cfg:
            cfg[k] = v
            mudou = True

    return cfg, mudou

def carregar_config():
    caminho = caminho_config()
    cfg = CONFIG_PADRAO.copy()
    if os.path.exists(caminho):
        try:
            with open(caminho, "r", encoding="utf-8") as arq:
                loaded = json.load(arq)
                if isinstance(loaded, dict):
                    cfg.update(loaded)
        except Exception:
            cfg = CONFIG_PADRAO.copy()

    cfg, mudou = _migrar_config_antiga(cfg)
    if mudou:
        try:
            salvar_config(cfg)
        except Exception:
            pass
    return cfg

def salvar_config(config):
    try:
        os.makedirs(os.path.dirname(caminho_config()), exist_ok=True)
        with open(caminho_config(), "w", encoding="utf-8") as arq:
            json.dump(config, arq, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Erro ao salvar config: {e}")
        return False

def configurar_logger():
    caminho_log = os.path.join(pasta_aplicativo(), "Logs", "guido_downloader.log")
    os.makedirs(os.path.dirname(caminho_log), exist_ok=True)
    logger = logging.getLogger("GuidoDownloader")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = RotatingFileHandler(
            caminho_log, maxBytes=2 * 1024 * 1024,
            backupCount=5, encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(message)s",
            datefmt="%d/%m/%Y %H:%M:%S"
        ))
        logger.addHandler(handler)
    return logger, caminho_log

def formatar_bytes(n):
    try:
        n = float(n)
    except Exception:
        return "0 B"
    for unidade in ["B", "KB", "MB", "GB", "TB"]:
        if abs(n) < 1024:
            return f"{n:.1f} {unidade}"
        n /= 1024
    return f"{n:.1f} PB"

def calcular_estatisticas_pasta(caminho_pasta: str) -> dict:
    """Retorna tamanho total em bytes, quantidade de arquivos e quantidade de subpastas."""
    total_bytes = 0
    total_arquivos = 0
    total_pastas = 0
    try:
        for root, dirnames, filenames in os.walk(caminho_pasta):
            total_pastas += len(dirnames)
            total_arquivos += len(filenames)
            for fname in filenames:
                fpath = os.path.join(root, fname)
                try:
                    if os.path.isfile(fpath):
                        total_bytes += os.path.getsize(fpath)
                except Exception:
                    pass
    except Exception:
        pass
    return {
        "tamanho_bytes": total_bytes,
        "qtd_arquivos": total_arquivos,
        "qtd_pastas": total_pastas,
    }


def eh_torrent_ou_magnet(entrada: str) -> bool:
    s = (entrada or "").strip()
    if s.lower().startswith("magnet:?"):
        return True
    if s.lower().endswith(".torrent") and os.path.exists(s):
        return True
    return False


def extrair_metadados_torrent(entrada: str) -> dict:
    """Extrai nome e tamanho aproximado de um arquivo .torrent ou magnet link."""
    s = (entrada or "").strip()
    titulo = "Torrent"
    tamanho_fmt = "Tamanho variável"
    resolucao = "Torrent"
    duracao = "P2P"

    if s.lower().startswith("magnet:?"):
        m_dn = re.search(r"[?&]dn=([^&]+)", s)
        if m_dn:
            titulo = urllib.request.unquote_plus(m_dn.group(1)).strip() or "Magnet Link"
        else:
            m_xt = re.search(r"urn:btih:([a-zA-Z0-9]+)", s)
            titulo = f"Magnet [{m_xt.group(1)[:12]}]" if m_xt else "Magnet Link"
        m_xl = re.search(r"[?&]xl=(\d+)", s)
        if m_xl:
            try:
                tamanho_fmt = formatar_bytes(int(m_xl.group(1)))
            except Exception:
                pass
        return {
            "titulo": titulo,
            "duracao": duracao,
            "tamanho": tamanho_fmt,
            "resolucao": resolucao,
            "thumb_data": None,
        }

    if os.path.exists(s):
        titulo = os.path.splitext(os.path.basename(s))[0] or "Torrent"
        try:
            with open(s, "rb") as f:
                raw = f.read()
            m_name = re.search(rb"4:name(\d+):", raw)
            if m_name:
                tam_nome = int(m_name.group(1))
                inicio = m_name.end()
                nome_bytes = raw[inicio:inicio + tam_nome]
                nome_dec = nome_bytes.decode("utf-8", errors="ignore").strip()
                if nome_dec:
                    titulo = nome_dec
            tamanhos = [int(x) for x in re.findall(rb"6:lengthi(\d+)e", raw)]
            if tamanhos:
                tamanho_fmt = formatar_bytes(sum(tamanhos))
        except Exception:
            pass

    return {
        "titulo": titulo,
        "duracao": duracao,
        "tamanho": tamanho_fmt,
        "resolucao": resolucao,
        "thumb_data": None,
    }


def notificar_status(origem, mensagem: str, progresso=None):
    """Atualiza a barra de status inferior da janela principal."""
    try:
        app_win = origem if hasattr(origem, "set_status_sistema") else getattr(origem, "parent_app", None)
        if app_win and hasattr(app_win, "set_status_sistema"):
            app_win.set_status_sistema(mensagem, progresso)
    except Exception:
        pass


def extrair_metadados_galeria_nhentai(url: str) -> dict:
    """Adaptação do motor de metadados de galeria do appv2.7 para a 2.10.3."""
    titulo = "Galeria de Imagens"
    thumb_data = None
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read()

        soup = BeautifulSoup(html, "html.parser")
        if soup.title and soup.title.string:
            titulo = soup.title.string.replace(" - nhentai", "").strip() or titulo

        og_img = soup.find("meta", property="og:image")
        capa_url = og_img.get("content") if og_img else None
        if capa_url:
            if capa_url.startswith("//"):
                capa_url = "https:" + capa_url
            elif capa_url.startswith("/"):
                capa_url = urljoin(url, capa_url)
            req_img = urllib.request.Request(capa_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req_img, timeout=10) as resp_img:
                thumb_data = resp_img.read()
    except Exception:
        pass

    return {
        "url": url,
        "titulo": titulo,
        "duracao": "Galeria",
        "resolucao": "Imagens",
        "tamanho": "Múltiplos arquivos",
        "tipo_extrator": "gallery_dl",
        "thumbnail_data": thumb_data,
    }

def _parsear_arquivos_torrent(caminho_torrent: str) -> dict:
    """Extrai nome, tamanho total e lista de arquivos de um .torrent (bencode básico)."""
    nome_padrao = os.path.splitext(os.path.basename(caminho_torrent))[0] or "Torrent"
    arquivos = []
    tamanho_total = 0

    try:
        with open(caminho_torrent, "rb") as f:
            raw = f.read()

        # Tenta extrair nome principal
        m_name = re.search(rb"4:name(\d+):", raw)
        if m_name:
            tam_nome = int(m_name.group(1))
            inicio = m_name.end()
            nome_dec = raw[inicio:inicio + tam_nome].decode("utf-8", errors="ignore").strip()
            if nome_dec:
                nome_padrao = nome_dec

        # Tenta extrair pares de length + path em torrents multi-arquivo
        pares = re.findall(rb"6:lengthi(\d+)e4:pathl(.*?)e", raw, flags=re.DOTALL)
        if pares:
            for tam_b, path_b in pares:
                tam = int(tam_b)
                partes = re.findall(rb"(\d+):([^:]+)", path_b)
                if partes:
                    nome_arq = "/".join(
                        p[1][:int(p[0])].decode("utf-8", errors="ignore")
                        for p in partes
                        if p[1][:int(p[0])]
                    )
                else:
                    nome_arq = path_b.decode("utf-8", errors="ignore")
                nome_arq = nome_arq.strip() or f"arquivo_{len(arquivos) + 1}"
                arquivos.append({"nome": nome_arq, "tamanho": tam, "selecionado": True})
                tamanho_total += tam
        else:
            # Torrent de arquivo único
            m_len = re.search(rb"6:lengthi(\d+)e", raw)
            if m_len:
                tam = int(m_len.group(1))
                arquivos.append({"nome": nome_padrao, "tamanho": tam, "selecionado": True})
                tamanho_total = tam
    except Exception:
        pass

    if not arquivos:
        arquivos.append({"nome": nome_padrao, "tamanho": 0, "selecionado": True})

    return {
        "nome": nome_padrao,
        "tamanho_total": tamanho_total,
        "arquivos": arquivos,
    }


# ==============================================================================
# VLC EMBUTIDO — deve ficar DEPOIS de pasta_aplicativo() (fim da Seção 3)
# ==============================================================================
VLC_DISPONIVEL = False
VLC_INSTANCE = None
vlc = None  # referência global ao módulo python-vlc

def inicializar_vlc_embedded():
    """Carrega o VLC embutido na pasta vlc_embedded/ do app."""
    global VLC_DISPONIVEL, VLC_INSTANCE, vlc

    pasta_vlc = os.path.join(pasta_aplicativo(), "vlc_embedded")
    libvlc_dll = os.path.join(pasta_vlc, "libvlc.dll")
    plugins_path = os.path.join(pasta_vlc, "plugins")

    if not os.path.exists(libvlc_dll):
        print(f"[VLC] libvlc.dll não encontrado em: {libvlc_dll}")
        return False
    if not os.path.isdir(plugins_path):
        print(f"[VLC] pasta plugins não encontrada em: {plugins_path}")
        return False

    # IMPORTANTE: garante que o import vlc use o DLL EMBUTIDO,
    # não o VLC instalado no sistema (se houver)
    if sys.platform.startswith("win"):
        try:
            os.add_dll_directory(pasta_vlc)
        except (OSError, AttributeError):
            pass
        os.environ["PATH"] = pasta_vlc + os.pathsep + os.environ.get("PATH", "")

    try:
        import vlc as _vlc_mod
        vlc = _vlc_mod
        VLC_INSTANCE = _vlc_mod.Instance(
            "--no-video-title-show",
            "--no-overlay",
            "--avcodec-hw=none",
            "--vout=direct3d9",
            "--quiet",
        )
        VLC_DISPONIVEL = True
        print(f"[VLC] ✅ VLC embutido inicializado: {_vlc_mod.libvlc_get_version()}")
        return True
    except Exception as e:
        print(f"[VLC] ❌ Falha ao inicializar: {e}")
        return False


# ==============================================================================
# 4. CAMADA DE BANCO DE DADOS (SQLite)
# ==============================================================================
def caminho_db():
    return os.path.join(pasta_aplicativo(), "Data", "biblioteca.db")


def conectar_db():
    os.makedirs(os.path.join(pasta_aplicativo(), "Data"), exist_ok=True)
    conn = sqlite3.connect(caminho_db())
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS midias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caminho TEXT UNIQUE,
            nome TEXT,
            tipo TEXT,
            tamanho INTEGER,
            oculto INTEGER DEFAULT 0,
            tags TEXT DEFAULT '',
            favorito INTEGER DEFAULT 0,
            data_adicionado TEXT DEFAULT ''
        )
    ''')

    # Migração automática para bancos de versões anteriores
    cursor.execute("PRAGMA table_info(midias)")
    colunas = [row[1] for row in cursor.fetchall()]
    if "data_adicionado" not in colunas:
        cursor.execute("ALTER TABLE midias ADD COLUMN data_adicionado TEXT DEFAULT ''")

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pastas_ocultas (
            caminho TEXT PRIMARY KEY
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lixeira (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caminho_original TEXT,
            nome TEXT,
            tipo TEXT,
            tamanho INTEGER,
            tags TEXT DEFAULT '',
            favorito INTEGER DEFAULT 0,
            data_exclusao TEXT,
            caminho_temp TEXT
        )
    ''')

    # Índices para acelerar consultas (crucial com varredura no splash e 2 raízes)
    try:
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_midias_caminho ON midias(caminho)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_midias_tipo    ON midias(tipo)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_midias_oculto  ON midias(oculto)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_midias_data    ON midias(data_adicionado)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_midias_nome    ON midias(nome)")
    except Exception:
        pass

    conn.commit()
    return conn


def carregar_biblioteca():
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute("SELECT caminho, tags FROM midias")
    registros = cursor.fetchall()
    conn.close()
    bib = {}
    for caminho, tags_str in registros:
        tags_lista = [t.strip() for t in tags_str.split(",") if t.strip()]
        bib[caminho] = {"tags": tags_lista}
    return bib

def caminho_pertence_a_raizes(caminho, raizes):
    """True se o caminho está dentro de alguma das pastas raiz informadas."""
    if not caminho:
        return False
    c = os.path.normcase(os.path.normpath(caminho))
    for raiz in raizes or []:
        if not raiz:
            continue
        r = os.path.normcase(os.path.normpath(raiz))
        if c == r or c.startswith(r + os.sep):
            return True
    return False


def podar_midias_fora_das_raizes(raizes):
    """Remove do banco as mídias (e pastas ocultas) que não estão dentro das raízes mapeadas.
    Retorna quantas mídias foram removidas. Sem raízes informadas, não remove nada."""
    if not raizes:
        return 0
    removidos = 0
    conn = conectar_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, caminho FROM midias WHERE tipo != 'pasta'")
        for reg_id, cam_db in cursor.fetchall():
            if not caminho_pertence_a_raizes(cam_db, raizes):
                cursor.execute("DELETE FROM midias WHERE id = ?", (reg_id,))
                removidos += 1
        cursor.execute("SELECT caminho FROM pastas_ocultas")
        for (cam_pasta,) in cursor.fetchall():
            if not caminho_pertence_a_raizes(cam_pasta, raizes):
                cursor.execute("DELETE FROM pastas_ocultas WHERE caminho = ?", (cam_pasta,))
        conn.commit()
    finally:
        conn.close()
    return removidos


def aplicar_icone_aplicativo(app):
    """Define o ícone gd_icon.ico na janela e na barra de tarefas do Windows.
    Retorna o QIcon (ou None se o arquivo não for encontrado)."""
    # Identificador próprio do app: sem ele o Windows agrupa a janela sob o ícone do Python
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("GuidoDownloader.App.1")
        except Exception:
            pass

    from PyQt6.QtGui import QIcon
    candidatos = [os.path.join(pasta_aplicativo(), "gd_icon.ico")]
    if getattr(sys, "_MEIPASS", None):
        candidatos.append(os.path.join(sys._MEIPASS, "gd_icon.ico"))
    try:
        candidatos.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gd_icon.ico"))
    except Exception:
        pass

    for caminho in candidatos:
        if os.path.isfile(caminho):
            icone = QIcon(caminho)
            app.setWindowIcon(icone)
            return icone
    print("[Ícone] gd_icon.ico não encontrado na pasta do aplicativo.")
    return None

def abrir_propriedades_windows(caminho):
    """Abre a janela 'Propriedades' do Windows para o arquivo. Retorna True se conseguiu."""
    if not sys.platform.startswith("win"):
        return False
    try:
        import ctypes
        from ctypes import wintypes

        class SHELLEXECUTEINFOW(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("fMask", ctypes.c_ulong),
                ("hwnd", ctypes.c_void_p),
                ("lpVerb", wintypes.LPCWSTR),
                ("lpFile", wintypes.LPCWSTR),
                ("lpParameters", wintypes.LPCWSTR),
                ("lpDirectory", wintypes.LPCWSTR),
                ("nShow", ctypes.c_int),
                ("hInstApp", ctypes.c_void_p),
                ("lpIDList", ctypes.c_void_p),
                ("lpClass", wintypes.LPCWSTR),
                ("hkeyClass", ctypes.c_void_p),
                ("dwHotKey", wintypes.DWORD),
                ("hIconOrMonitor", ctypes.c_void_p),
                ("hProcess", ctypes.c_void_p),
            ]

        SEE_MASK_INVOKEIDLIST = 0x0000000C
        info = SHELLEXECUTEINFOW()
        info.cbSize = ctypes.sizeof(info)
        info.fMask = SEE_MASK_INVOKEIDLIST
        info.hwnd = None
        info.lpVerb = "properties"
        info.lpFile = os.path.normpath(caminho)
        info.nShow = 1
        return bool(ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(info)))
    except Exception as e:
        print(f"[Propriedades] erro: {e}")
        return False

# ==============================================================================
# 5. COMPONENTES VISUAIS REUTILIZÁVEIS
# ==============================================================================
class ElidedLabel(QLabel):
    """QLabel que corta textos longos automaticamente com reticências (...)."""
    def __init__(self, texto="", parent=None):
        super().__init__(texto, parent)
        self._texto_completo = texto
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def setText(self, texto):
        self._texto_completo = texto
        self.setToolTip(texto)
        super().setText(texto)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._elidir()

    def _elidir(self):
        fm = self.fontMetrics()
        elidido = fm.elidedText(
            self._texto_completo,
            Qt.TextElideMode.ElideRight,
            self.width()
        )
        super().setText(elidido)

class VideoHoverPreview(QWidget):
    """Widget que mostra thumbnail de vídeo em repouso e, ao passar o mouse,
    cria um player VLC mudo que toca no meio da linha do tempo por no máximo 5s.
    Singleton: apenas 1 preview ativo por vez."""
    _instancia_ativa = None

    def __init__(self, caminho_video, parent=None):
        super().__init__(parent)
        self.caminho_video = caminho_video
        self._vlc_player = None
        self._timer_parar = None
        self._tocando = False
        self._thumbnail_pixmap = None
        self._hwnd_conectado = False

        self.setFixedSize(280, 158)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(estilo_tema("background-color: #334155; border-radius: 6px;"))

        # Surface nativa para o VLC renderizar.
        # IMPORTANTE: WA_DontCreateNativeAncestors deve ser definido ANTES de WA_NativeWindow,
        # para que só esta surface vire janela nativa (e não a janela inteira do app,
        # o que fazia os diálogos modais ficarem bloqueados).
        self.video_surface = QWidget(self)
        self.video_surface.setFixedSize(280, 158)
        self.video_surface.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors, True)
        self.video_surface.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.video_surface.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self.video_surface.setStyleSheet(estilo_tema("background-color: #000000; border-radius: 6px;"))

        # Label sobreposta para mostrar thumbnail quando não está tocando
        self.lbl_conteudo = QLabel(self)
        self.lbl_conteudo.setFixedSize(280, 158)
        self.lbl_conteudo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_conteudo.setStyleSheet(
            estilo_tema("background-color: transparent; color: #94a3b8; font-size: 32px;")
        )
        self.lbl_conteudo.setText("🎬")
        self.lbl_conteudo.raise_()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.video_surface)

        self.video_surface.hide()
        self._carregar_thumbnail()

    def _carregar_thumbnail(self):
        """Carrega a thumbnail do vídeo (do cache ou gera via ffmpeg)."""
        self._parar_preview()
        self._thumbnail_pixmap = None
        self.lbl_conteudo.clear()
        self.lbl_conteudo.setText("🎬")
        try:
            nome_hash = hashlib.md5(self.caminho_video.encode('utf-8')).hexdigest()
            caminho_cache = os.path.join(
                pasta_aplicativo(), "Data", "Thumbs", f"{nome_hash}.jpg"
            )
            if os.path.exists(caminho_cache):
                pixmap = QPixmap(caminho_cache)
                if not pixmap.isNull():
                    self._thumbnail_pixmap = pixmap
                    scaled = pixmap.scaled(
                        280, 158, Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )
                    self.lbl_conteudo.setPixmap(scaled)
                    return

            # Gera thumbnail via ffmpeg
            caminho_ffmpeg = os.path.join(pasta_aplicativo(), "ffmpeg", "ffmpeg.exe")
            if os.path.exists(caminho_ffmpeg) and os.path.exists(self.caminho_video):
                comando = [
                    caminho_ffmpeg, "-ss", "00:00:02", "-i", self.caminho_video,
                    "-vframes", "1",
                    "-vf", "scale=280:158:force_original_aspect_ratio=decrease,"
                            "pad=280:158:(ow-iw)/2:(oh-ih)/2",
                    "-y", caminho_cache
                ]
                subprocess.run(
                    comando, capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                if os.path.exists(caminho_cache):
                    pixmap = QPixmap(caminho_cache)
                    if not pixmap.isNull():
                        self._thumbnail_pixmap = pixmap
                        scaled = pixmap.scaled(
                            280, 158, Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation
                        )
                        self.lbl_conteudo.setPixmap(scaled)
        except Exception as e:
            print(f"[VideoHoverPreview] erro ao carregar thumbnail: {e}")

    def enterEvent(self, event):
        super().enterEvent(event)
        # Respeita a config de preview
        parent_app = self.parent()
        while parent_app and not hasattr(parent_app, "config"):
            parent_app = parent_app.parent()
        if parent_app and hasattr(parent_app, "config"):
            if not parent_app.config.get("preview_hover_video", True):
                return

        # Singleton: para qualquer preview ativo anterior
        if (VideoHoverPreview._instancia_ativa
                and VideoHoverPreview._instancia_ativa is not self):
            VideoHoverPreview._instancia_ativa._parar_preview()
        VideoHoverPreview._instancia_ativa = self
        self._iniciar_preview()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._parar_preview()
        if VideoHoverPreview._instancia_ativa is self:
            VideoHoverPreview._instancia_ativa = None

    def _iniciar_preview(self):
        """Cria player VLC mudo e toca no meio da linha do tempo."""
        if self._tocando or self._vlc_player is not None or not self.isVisible():
            return
        # Verifica se o arquivo existe e se o VLC está disponível
        if not os.path.exists(self.caminho_video):
            return
        if not VLC_DISPONIVEL or VLC_INSTANCE is None:
            return

        try:
            # Garante que a surface está visível com geometria válida
            self.video_surface.show()
            self.lbl_conteudo.hide()

            # Cria o player VLC
            self._vlc_player = VLC_INSTANCE.media_player_new()
            self._vlc_player.audio_set_mute(True)
            self._vlc_player.audio_set_volume(0)

            # Carrega a mídia
            media = VLC_INSTANCE.media_new(self.caminho_video)
            self._vlc_player.set_media(media)

            # Conecta o HWND da surface nativa
            wid = int(self.video_surface.winId())
            if wid:
                if sys.platform.startswith("win"):
                    self._vlc_player.set_hwnd(wid)
                elif sys.platform.startswith("linux"):
                    self._vlc_player.set_xwindow(wid)
                elif sys.platform == "darwin":
                    self._vlc_player.set_nsobject(wid)
            self._hwnd_conectado = True

            # Quando os metadados estiverem prontos, posiciona no meio e toca
            # VLC não tem sinal direto, então usamos um timer para checar
            self._timer_espera = QTimer(self)
            self._timer_espera.setSingleShot(True)
            self._timer_espera.timeout.connect(self._posicionar_e_tocar)
            self._timer_espera.start(300)  # 300ms para carregar

        except Exception as e:
            print(f"[VideoHoverPreview] erro ao iniciar player VLC: {e}")
            self._restaurar_thumbnail()

    def _posicionar_e_tocar(self):
        """Posiciona no meio do vídeo e inicia a reprodução."""
        try:
            if not self._vlc_player:
                return
            duracao = self._vlc_player.get_length()
            if duracao and duracao > 0:
                # Posiciona no meio (ou 2s antes do meio se for muito longo)
                meio = max(2000, duracao // 2)
                self._vlc_player.set_time(meio)
                self._vlc_player.play()
                self._tocando = True

                # Timer para parar após 5s
                self._timer_parar = QTimer(self)
                self._timer_parar.setSingleShot(True)
                self._timer_parar.timeout.connect(self._parar_preview)
                self._timer_parar.start(5000)
            else:
                # Ainda não carregou, tenta novamente em 200ms (máx 3 tentativas)
                if not hasattr(self, "_tentativas"):
                    self._tentativas = 0
                self._tentativas += 1
                if self._tentativas < 3:
                    self._timer_espera.start(200)
                else:
                    self._restaurar_thumbnail()
        except Exception as e:
            print(f"[VideoHoverPreview] erro ao posicionar: {e}")
            self._restaurar_thumbnail()

    def _parar_preview(self):
        """Para o preview e restaura a thumbnail."""
        if getattr(self, "_timer_espera", None) is not None:
            self._timer_espera.stop()
            self._timer_espera = None
        if self._timer_parar:
            self._timer_parar.stop()
            self._timer_parar = None
        if self._vlc_player:
            try:
                self._vlc_player.stop()
                self._vlc_player.release()
            except Exception:
                pass
            self._vlc_player = None
        self._hwnd_conectado = False
        self._tocando = False
        self._tentativas = 0
        self._restaurar_thumbnail()

    def _restaurar_thumbnail(self):
        """Mostra a thumbnail novamente."""
        self.video_surface.hide()
        if self._thumbnail_pixmap and not self._thumbnail_pixmap.isNull():
            scaled = self._thumbnail_pixmap.scaled(
                280, 158, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.lbl_conteudo.setPixmap(scaled)
        else:
            self.lbl_conteudo.setText("🎬")
        self.lbl_conteudo.show()
        self.lbl_conteudo.raise_()

    def hideEvent(self, event):
        self._parar_preview()
        if VideoHoverPreview._instancia_ativa is self:
            VideoHoverPreview._instancia_ativa = None
        super().hideEvent(event)

    def closeEvent(self, event):
        """Garante que o player seja destruído ao fechar o widget."""
        self._parar_preview()
        super().closeEvent(event)

# ==============================================================================
# 6. SPLASH SCREEN E WORKERS EM SEGUNDO PLANO (THREADS)
# ==============================================================================
class LibraryScanWorker(QThread):
    """Varre as pastas raiz da biblioteca em background, atualizando o banco de dados."""
    progresso = pyqtSignal(int, str)
    concluido = pyqtSignal(dict)
    erro = pyqtSignal(str)

    def __init__(self, raizes, parent=None):
        super().__init__(parent)
        # Todas as raízes configuradas (mesmo se alguma estiver offline) e só as disponíveis
        self.raizes_configuradas = [r for r in (raizes or []) if r]
        self.raizes = [r for r in self.raizes_configuradas if os.path.isdir(r)]
        self._cancelado = False

    def cancelar(self):
        self._cancelado = True

    def run(self):
        if not self.raizes:
            self.erro.emit("Nenhuma pasta raiz válida encontrada.")
            self.concluido.emit({"novos": 0, "removidos": 0, "total": 0})
            return

        ext_video = {".mp4", ".mkv", ".avi", ".mov", ".webm"}
        ext_foto  = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
        ext_audio = {".mp3", ".wav", ".ogg", ".m4a", ".flac"}
        ext_validas = ext_video | ext_foto | ext_audio

        arquivos_no_disco = set()
        total_pastas = len(self.raizes)
        for idx_raiz, raiz in enumerate(self.raizes, 1):
            if self._cancelado:
                break
            self.progresso.emit(
                int(((idx_raiz - 1) / max(1, total_pastas)) * 50),
                f"Varrendo pasta {idx_raiz}/{total_pastas}: {os.path.basename(raiz) or raiz}"
            )
            try:
                for raiz_dir, _dirs, arquivos in os.walk(raiz):
                    if self._cancelado:
                        break
                    for nome_arq in arquivos:
                        caminho_completo = os.path.join(raiz_dir, nome_arq)
                        if not os.path.isfile(caminho_completo):
                            continue
                        if os.path.splitext(nome_arq)[1].lower() in ext_validas:
                            arquivos_no_disco.add(os.path.normpath(caminho_completo))
            except Exception as e:
                print(f"[LibraryScanWorker] erro ao varrer {raiz}: {e}")

        if self._cancelado:
            self.concluido.emit({"novos": 0, "removidos": 0, "total": 0})
            return

        arquivos_no_disco_lower = {a.lower() for a in arquivos_no_disco}

        self.progresso.emit(55, "Sincronizando com o banco de dados...")
        removidos = 0
        novos_lista = []
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT id, caminho FROM midias WHERE tipo != 'pasta'")
            todos = cursor.fetchall()

            existentes_lower = set()
            for reg_id, cam_db in todos:
                cam_norm = os.path.normpath(cam_db or "")

                # 1) Fora de TODAS as pastas mapeadas (ex.: pasta raiz anterior): remove do banco
                if not caminho_pertence_a_raizes(cam_norm, self.raizes_configuradas):
                    cursor.execute("DELETE FROM midias WHERE id = ?", (reg_id,))
                    removidos += 1
                    continue

                # 2) Pertence a uma raiz mapeada que está OFFLINE (HD externo, rede): preserva
                if not caminho_pertence_a_raizes(cam_norm, self.raizes):
                    existentes_lower.add(cam_norm.lower())
                    continue

                # 3) Raiz disponível: remove se o arquivo não existe mais no disco
                if cam_norm.lower() not in arquivos_no_disco_lower or not os.path.exists(cam_norm):
                    cursor.execute("DELETE FROM midias WHERE id = ?", (reg_id,))
                    removidos += 1
                else:
                    existentes_lower.add(cam_norm.lower())

            self.progresso.emit(80, "Inserindo novos registros...")

            for caminho_completo in sorted(arquivos_no_disco):
                if caminho_completo.lower() in existentes_lower:
                    continue
                nome_arq = os.path.basename(caminho_completo)
                ext = os.path.splitext(nome_arq)[1].lower()
                if ext in ext_video:
                    tipo = "video"
                elif ext in ext_foto:
                    tipo = "foto"
                elif ext in ext_audio:
                    tipo = "audio"
                else:
                    continue
                try:
                    tamanho = os.path.getsize(caminho_completo)
                except Exception:
                    tamanho = 0
                nome_sem_ext = os.path.splitext(nome_arq)[0]
                data_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                novos_lista.append((caminho_completo, nome_sem_ext, tipo, tamanho, data_agora))

            if novos_lista:
                cursor.executemany(
                    "INSERT OR IGNORE INTO midias (caminho, nome, tipo, tamanho, data_adicionado) "
                    "VALUES (?, ?, ?, ?, ?)",
                    novos_lista
                )
            conn.commit()
            conn.close()
        except Exception as e:
            self.erro.emit(f"Erro ao sincronizar banco: {e}")
            print(f"[LibraryScanWorker] {e}")

        total_final = 0
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM midias WHERE tipo != 'pasta'")
            row = cursor.fetchone()
            if row:
                total_final = row[0] or 0
            conn.close()
        except Exception:
            pass

        self.progresso.emit(100, "Biblioteca atualizada")
        self.concluido.emit({
            "novos": len(novos_lista),
            "removidos": removidos,
            "total": total_final,
        })


class SplashScreenDialog(QWidget):
    """Splash screen que exibe progresso REAL da varredura da biblioteca.
    Só fecha quando: (1) tempo mínimo de 2s OK E (2) LibraryScanWorker concluiu."""
    carregamento_concluido = pyqtSignal(dict)  # emite o dict de contagens do scan

    def __init__(self, versao_str: str, parent=None):
        super().__init__(parent, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setFixedSize(460, 220)

        self._tempo_minimo_ms = 2000
        self._inicio_ms = int(time.time() * 1000)
        self._scan_concluido = False
        self._resultado_scan = {"novos": 0, "removidos": 0, "total": 0}

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {BG_CARD};
                border: 1px solid {BG_INPUT};
                border-radius: 10px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(10)

        lbl_app = TitleLabel("Guido Downloader", self)
        lbl_app.setStyleSheet(f"color: {TEXT_LIGHT}; background: transparent; border: none;")
        layout.addWidget(lbl_app)

        lbl_ver = CaptionLabel(f"Versão {versao_str}", self)
        lbl_ver.setStyleSheet(f"color: {TEXT_MUTED}; background: transparent; border: none;")
        layout.addWidget(lbl_ver)

        layout.addSpacing(8)

        self.lbl_etapa = BodyLabel(ui('Atualizando biblioteca...'), self)
        self.lbl_etapa.setStyleSheet(f"color: {TEXT_LIGHT}; background: transparent; border: none;")
        layout.addWidget(self.lbl_etapa)

        self.barra = ProgressBar(self)
        self.barra.setFixedHeight(10)
        self.barra.setValue(0)
        layout.addWidget(self.barra)

        self.lbl_pct = CaptionLabel("0%", self)
        self.lbl_pct.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.lbl_pct.setStyleSheet(f"color: {TEXT_MUTED}; background: transparent; border: none;")
        layout.addWidget(self.lbl_pct)

        self._centralizar_na_tela()

        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _centralizar_na_tela(self):
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            x = geo.x() + (geo.width() - self.width()) // 2
            y = geo.y() + (geo.height() - self.height()) // 2
            self.move(x, y)

    def definir_etapa(self, valor: int, texto: str):
            """Atualiza progresso e texto (compatível com o sinal progresso(int, str))."""
            self.lbl_etapa.setText(str(texto))
            v = max(0, min(100, int(valor)))
            self.barra.setValue(v)
            self.lbl_pct.setText(f"{v}%")

    def marcar_scan_concluido(self, resultado: dict):
        """Chamado quando o LibraryScanWorker termina."""
        self._scan_concluido = True
        self._resultado_scan = resultado or {"novos": 0, "removidos": 0, "total": 0}

    def _tick(self):
        decorrido = int(time.time() * 1000) - self._inicio_ms

        # Se o scan ainda não acabou, apenas mostra progresso suave até 95%
        if not self._scan_concluido:
            progresso_tempo = min(95, int((decorrido / max(1, self._tempo_minimo_ms)) * 60) + 5)
            if progresso_tempo > self.barra.value():
                self.barra.setValue(progresso_tempo)
                self.lbl_pct.setText(f"{progresso_tempo}%")
            return

        # Scan acabou — garante mínimo de 2s na tela
        if decorrido < self._tempo_minimo_ms:
            restante_ratio = decorrido / self._tempo_minimo_ms
            val = max(self.barra.value(), min(99, int(60 + restante_ratio * 39)))
            self.barra.setValue(val)
            self.lbl_pct.setText(f"{val}%")
            return

        # Tudo OK — fecha
        self.barra.setValue(100)
        self.lbl_pct.setText("100%")
        self._timer.stop()
        self.carregamento_concluido.emit(self._resultado_scan)
        self.close()
        self.deleteLater()


_THUMB_SLOTS = threading.BoundedSemaphore(3)

class ThumbWorker(QThread):
    """Gera e armazena em cache miniaturas de fotos e vídeos."""
    thumb_pronta = pyqtSignal(str, QPixmap)

    def __init__(self, caminho_arquivo, tipo_media, parent=None):
        super().__init__(parent)
        self.caminho = caminho_arquivo
        self.tipo = tipo_media

    def run(self):
        try:
            nome_hash = hashlib.md5(self.caminho.encode('utf-8')).hexdigest()
            caminho_cache = os.path.join(pasta_aplicativo(), "Data", "Thumbs", f"{nome_hash}.jpg")
            if os.path.exists(caminho_cache):
                pixmap = QPixmap(caminho_cache)
                if not pixmap.isNull():
                    self.thumb_pronta.emit(self.caminho, pixmap)
                    return

            if self.tipo == "foto":
                img = Image.open(self.caminho).convert("RGB")
                img.thumbnail((280, 200), Image.Resampling.LANCZOS)
                img.save(caminho_cache, "JPEG", quality=85)
                pixmap = QPixmap(caminho_cache)
                self.thumb_pronta.emit(self.caminho, pixmap)
                return

            if self.tipo == "video":
                caminho_ffmpeg = os.path.join(pasta_aplicativo(), "ffmpeg", "ffmpeg.exe")
                if os.path.exists(caminho_ffmpeg):
                    comando = [
                        caminho_ffmpeg, "-ss", "00:00:02", "-i", self.caminho,
                        "-vframes", "1",
                        "-vf", "scale=280:200:force_original_aspect_ratio=decrease,pad=280:200:(ow-iw)/2:(oh-ih)/2",
                        "-y", caminho_cache
                    ]
                    with _THUMB_SLOTS:
                        subprocess.run(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=30)
                    if os.path.exists(caminho_cache):
                        pixmap = QPixmap(caminho_cache)
                        self.thumb_pronta.emit(self.caminho, pixmap)
                        return

            self.thumb_pronta.emit(self.caminho, QPixmap())
        except Exception as e:
            print(f"Erro ao gerar thumb: {e}")
            self.thumb_pronta.emit(self.caminho, QPixmap())



# External tools: no Python installation is required on the target PC.
class DownloadCancelled(Exception): pass
class UnsupportedError(Exception): pass

class ExternalYoutubeDL:
    def __init__(self, options): self.options = options
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def command(self):
        tools = Path(pasta_aplicativo()) / 'tools'
        cmd = [str(tools / 'yt-dlp.exe'), '--ignore-config', '--no-playlist']
        deno = tools / 'deno.exe'
        if deno.is_file(): cmd += ['--js-runtimes', 'deno:' + str(deno)]
        return cmd
    def extract_info(self, url, download=False):
        p = subprocess.run(self.command()+['--dump-single-json','--skip-download','--',url], capture_output=True, encoding='utf-8', errors='replace', timeout=120, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0), check=True)
        return json.loads(p.stdout)
    def download(self, urls):
        o=self.options
        cmd=self.command()+['--newline','--progress','--progress-template','download:GUIDO:%(progress._percent_str)s','-f',o['format'],'-o',o['outtmpl'],'--ffmpeg-location',o['ffmpeg_location']]
        if o.get('postprocessors'): cmd += ['-x','--audio-format','mp3','--audio-quality','192K']
        cmd += ['--']+urls
        p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        lines=queue.Queue(maxsize=256)
        stop = threading.Event()
        def enqueue(line):
            while not stop.is_set():
                try: lines.put(line, timeout=.2); return
                except queue.Full: pass
        def read():
            try:
                for line in p.stdout: enqueue(line)
            finally: enqueue(None)
        threading.Thread(target=read,daemon=True).start()
        last=''
        try:
            while True:
                for hook in o.get('progress_hooks',[]): hook({'status':'waiting'})
                try: line=lines.get(timeout=.2)
                except queue.Empty: continue
                if line is None: break
                last=line.strip() or last
                m=re.search(r'GUIDO:\s*([0-9.]+)%',line)
                if m:
                    for hook in o.get('progress_hooks',[]): hook({'status':'downloading','total_bytes':10000,'downloaded_bytes':int(float(m.group(1))*100)})
            if p.wait(): raise RuntimeError(last or 'yt-dlp failed')
        finally:
            stop.set()
            if p.poll() is None:
                p.kill(); p.wait()
            p.stdout.close()

yt_dlp=SimpleNamespace(YoutubeDL=ExternalYoutubeDL,utils=SimpleNamespace(DownloadCancelled=DownloadCancelled,UnsupportedError=UnsupportedError))

class MetadataWorker(QThread):
    """Extrai título, duração, resolução e thumbnail da URL ou torrent antes do download."""
    metadados_prontos = pyqtSignal(int, dict)
    erro_metadados = pyqtSignal(int, str)

    def __init__(self, item_id, url, parent=None):
        super().__init__(parent)
        self.item_id = item_id
        self.url = url

    def run(self):
        try:
            if eh_torrent_ou_magnet(self.url):
                meta = extrair_metadados_torrent(self.url)
                self.metadados_prontos.emit(self.item_id, meta)
                return

            u = self.url.lower()
            if "nhentai" in u:
                meta = extrair_metadados_galeria_nhentai(self.url)
                self.metadados_prontos.emit(self.item_id, {
                    "titulo": meta.get("titulo") or "Galeria de Imagens",
                    "duracao": meta.get("duracao") or "Galeria",
                    "tamanho": meta.get("tamanho") or "Múltiplos arquivos",
                    "resolucao": meta.get("resolucao") or "Imagens",
                    "thumb_data": meta.get("thumbnail_data") or meta.get("thumb_data"),
                })
                return

            with yt_dlp.YoutubeDL({"skip_download": True, "quiet": True, "no_warnings": True}) as ydl:
                info = ydl.extract_info(self.url, download=False)

            titulo = info.get("title") or "Vídeo sem título"
            duracao_seg = info.get("duration") or 0
            if duracao_seg:
                h = int(duracao_seg) // 3600
                m = (int(duracao_seg) % 3600) // 60
                s = int(duracao_seg) % 60
                duracao_fmt = f"{h}h {m}m {s}s" if h else (f"{m}m {s}s" if m else f"{s}s")
            else:
                duracao_fmt = "—"

            formats = info.get("formats", [])
            alturas = [f.get("height") for f in formats if f.get("height")]
            resolucao = f"{max(alturas)}p" if alturas else "—"

            tamanho = info.get("filesize") or info.get("filesize_approx") or 0
            if not tamanho and formats:
                maior = max(formats, key=lambda f: f.get("height", 0))
                tamanho = maior.get("filesize") or maior.get("filesize_approx") or 0
            tam_fmt = f"{tamanho / (1024 * 1024):.1f} MB" if tamanho else "Tam. variável"

            thumb_data = None
            thumb_url = info.get("thumbnail")
            if thumb_url:
                try:
                    req = urllib.request.Request(thumb_url, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        thumb_data = resp.read()
                except Exception:
                    pass

            self.metadados_prontos.emit(self.item_id, {
                "titulo": titulo,
                "duracao": duracao_fmt,
                "tamanho": tam_fmt,
                "resolucao": resolucao,
                "thumb_data": thumb_data
            })
        except Exception as e:
            self.erro_metadados.emit(self.item_id, str(e)[:300])


class DownloadWorker(QThread):
    """Gerencia o download de vídeos (yt-dlp), galerias (gallery-dl / scraping), torrents e sites dedicados."""
    progresso = pyqtSignal(int, int, str)
    concluido = pyqtSignal(int, bool, str, str)

    GALERIAS_GDL = (
        "nhentai", "pornpics", "hentaifox", "hitomi", "gelbooru",
        "danbooru", "imgur", "pinterest", "xhamster", "eporner",
        "rule34video", "travesticomlocal"
    )

    def __init__(self, item_id, url, titulo_inicial, pasta_downloads, qualidade, forcar_inicio=False, parent=None):
        super().__init__(parent)
        self.item_id = item_id
        self.url = url
        self.titulo = titulo_inicial
        self.pasta = pasta_downloads
        self.qualidade = qualidade
        self.forcar_inicio = forcar_inicio
        self.cancelado = False

    def cancelar(self):
        self.cancelado = True

    def _eh_galeria(self):
        u = self.url.lower()
        return any(d in u for d in self.GALERIAS_GDL)

    def obter_metadados_galeria(self) -> dict:
        """Permite ao fluxo de metadados usar a mesma lógica sem passar pelo yt-dlp."""
        return extrair_metadados_galeria_nhentai(self.url)

    def run(self):
        if eh_torrent_ou_magnet(self.url):
            self._baixar_torrent()
            return

        u = self.url.lower()
        try:
            if "pornpics" in u:
                self._baixar_pornpics()
                return
            if "travesticomlocal" in u:
                self._baixar_travesticomlocal()
                return
            if "rule34video" in u:
                self._baixar_rule34video()
                return
            if "nhentai" in u:
                try:
                    self._baixar_nhentai_especifico()
                except Exception:
                    self._baixar_galeria()
                return
            if self._eh_galeria():
                self._baixar_galeria()
                return

            self.progresso.emit(self.item_id, 0, "Preparando...")
            time.sleep(0.1)

            titulo_real = self.titulo
            if not titulo_real or titulo_real == "Analisando...":
                titulo_real = f"video_{self.item_id}"
            titulo_limpo = re.sub(r'[<>:"/\\|?*]+', "", titulo_real).strip().rstrip(".")[:150]
            if not titulo_limpo:
                titulo_limpo = f"video_{self.item_id}"

            os.makedirs(self.pasta, exist_ok=True)
            caminho_saida = os.path.join(self.pasta, f"{titulo_limpo}.%(ext)s")
            formato = self._montar_formatos(self.qualidade)

            opcoes = {
                "format": formato,
                "outtmpl": caminho_saida,
                "noplaylist": True,
                "progress_hooks": [self._hook_progresso()],
                "quiet": True,
                "no_warnings": True,
                "noprogress": True,
                "logger": None,
                "ffmpeg_location": os.path.join(pasta_aplicativo(), "ffmpeg"),
            }
            if self.qualidade == "MP3":
                opcoes["postprocessors"] = [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192"
                }]

            self.progresso.emit(self.item_id, 0, "Baixando...")
            time.sleep(0.1)

            with yt_dlp.YoutubeDL(opcoes) as ydl:
                ydl.download([self.url])

            caminho_final = self._encontrar_arquivo_final(caminho_saida, self.qualidade)
            self._salvar_thumb_cache(caminho_final)
            self.concluido.emit(self.item_id, True, caminho_final, "")
        except yt_dlp.utils.DownloadCancelled:
            self.concluido.emit(self.item_id, False, "", "Cancelado pelo usuário")
        except yt_dlp.utils.UnsupportedError as e:
            self.concluido.emit(self.item_id, False, "", f"Unsupported URL: {e}")
        except Exception as e:
            msg = str(e)[:500]
            if "Unsupported URL" in msg and not msg.startswith("ERROR:"):
                msg = f"ERROR: {msg}"
            self.concluido.emit(self.item_id, False, "", msg)

    def _baixar_torrent(self):
        """Baixa .torrent ou magnet usando libtorrent (se disponível) ou aria2c, com suporte a Force Start."""
        os.makedirs(self.pasta, exist_ok=True)
        prefixo = "[Force Start] " if self.forcar_inicio else ""
        self.progresso.emit(self.item_id, 0, f"{prefixo}Iniciando torrent...")

        # 1) Tenta libtorrent em Python
        try:
            import libtorrent as lt
            ses = lt.session()
            ses.listen_on(6881, 6891)

            if self.url.lower().startswith("magnet:?"):
                params = lt.parse_magnet_uri(self.url)
                params.save_path = self.pasta
                if self.forcar_inicio:
                    params.flags |= lt.torrent_flags.auto_managed ^ lt.torrent_flags.auto_managed
                handle = ses.add_torrent(params)
            else:
                info = lt.torrent_info(self.url)
                handle = ses.add_torrent({"ti": info, "save_path": self.pasta})

            if self.forcar_inicio:
                try:
                    handle.auto_managed(False)
                    handle.resume()
                except Exception:
                    pass

            while not handle.is_seed():
                if self.cancelado:
                    ses.remove_torrent(handle)
                    self.concluido.emit(self.item_id, False, "", "Cancelado pelo usuário")
                    return
                s = handle.status()
                pct = int(s.progress * 100)
                vel = formatar_bytes(s.download_rate) + "/s"
                self.progresso.emit(self.item_id, pct, f"{prefixo}Torrent {pct}% ({vel})")
                time.sleep(0.5)

            nome_torrent = handle.status().name or self.titulo or "torrent_baixado"
            caminho_final = os.path.join(self.pasta, nome_torrent)
            if not os.path.exists(caminho_final):
                caminho_final = self.pasta
            self.concluido.emit(self.item_id, True, caminho_final, "")
            return
        except ImportError:
            pass
        except Exception as e:
            self.concluido.emit(self.item_id, False, "", f"Erro no libtorrent: {e}")
            return

        # 2) Fallback para aria2c (no PATH ou pasta do app)
        aria2_exe = os.path.join(pasta_aplicativo(), "aria2c.exe")
        if os.path.exists(aria2_exe):
            try:
                cmd = [
                    aria2_exe,
                    "--dir", self.pasta,
                    "--seed-time=0",
                    "--summary-interval=1",
                    self.url
                ]
                proc = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, creationflags=subprocess.CREATE_NO_WINDOW
                )
                ultimo_pct = 0
                for linha in proc.stdout:
                    if self.cancelado:
                        proc.terminate()
                        self.concluido.emit(self.item_id, False, "", "Cancelado pelo usuário")
                        return
                    m_pct = re.search(r"\((\d+)%\)", linha)
                    if m_pct:
                        ultimo_pct = int(m_pct.group(1))
                        self.progresso.emit(self.item_id, ultimo_pct, f"{prefixo}Torrent {ultimo_pct}%")
                proc.wait()
                if proc.returncode == 0:
                    self.progresso.emit(self.item_id, 100, "Concluído")
                    self.concluido.emit(self.item_id, True, self.pasta, "")
                else:
                    self.concluido.emit(self.item_id, False, "", f"aria2c finalizou com código {proc.returncode}")
                return
            except Exception as e:
                self.concluido.emit(self.item_id, False, "", f"Erro ao executar aria2c: {e}")
                return

        self.concluido.emit(
            self.item_id, False, "",
            "Nenhum cliente de torrent encontrado (instale 'libtorrent' via pip ou coloque 'aria2c.exe' na pasta do app)."
        )

    def _hook_progresso(self):
        def hook(dados):
            if self.cancelado:
                raise yt_dlp.utils.DownloadCancelled("Cancelado")
            if dados.get("status") == "downloading":
                total = dados.get("total_bytes") or dados.get("total_bytes_estimate")
                baixado = dados.get("downloaded_bytes", 0)
                if total and total > 0:
                    p = int((baixado / total) * 100)
                    self.progresso.emit(self.item_id, p, f"Baixando... {p}%")
            elif dados.get("status") == "finished":
                self.progresso.emit(self.item_id, 99, "Processando...")
        return hook

    def _baixar_galeria(self):
        self._baixar_galeria_gdl()

    def _baixar_galeria_gdl(self):
        self.progresso.emit(self.item_id, 0, "Baixando galeria...")
        os.makedirs(self.pasta, exist_ok=True)
        antes = {
            os.path.join(self.pasta, d) for d in os.listdir(self.pasta)
            if os.path.isdir(os.path.join(self.pasta, d))
        }
        comando = [
            os.path.join(pasta_aplicativo(), "tools", "gallery-dl.exe"),
            "-d", self.pasta, "--", self.url
        ]
        try:
            subprocess.run(
                comando, capture_output=True, text=True, check=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            depois = [
                os.path.join(self.pasta, d) for d in os.listdir(self.pasta)
                if os.path.isdir(os.path.join(self.pasta, d))
            ]
            novas = [p for p in depois if p not in antes]
            if novas:
                pasta_galeria = max(novas, key=os.path.getmtime)
            elif depois:
                pasta_galeria = max(depois, key=os.path.getmtime)
            else:
                pasta_galeria = self.pasta
            self.concluido.emit(self.item_id, True, pasta_galeria, "")
        except Exception as e:
            try:
                self._baixar_galeria_scraping()
            except Exception as e2:
                self.concluido.emit(self.item_id, False, "", f"{e} | {e2}")

    def _baixar_galeria_scraping(self):
        self.progresso.emit(self.item_id, 0, "Analisando galeria (scraping)...")
        req = urllib.request.Request(
            self.url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            html = resp.read().decode("utf-8", errors="ignore")

        soup = BeautifulSoup(html, "html.parser")
        imgs = []
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or img.get("data-original") or img.get("data-lazy-src")
            if not src:
                continue
            if src.startswith("//"):
                src = "https:" + src
            elif src.startswith("/"):
                src = urljoin(self.url, src)
            elif not src.startswith("http"):
                continue
            if any(ext in src.lower() for ext in (".jpg", ".jpeg", ".png", ".webp", ".gif")):
                imgs.append(src)

        vistos = set()
        imagens = []
        for i in imgs:
            if i not in vistos:
                vistos.add(i)
                imagens.append(i)

        if not imagens:
            raise Exception("Nenhuma imagem encontrada na página.")

        titulo_pag = soup.title.get_text(strip=True) if soup.title else "galeria"
        nome = re.sub(r'[<>:"/\\|?*]+', "", titulo_pag).strip().rstrip(".")[:80] or "galeria"
        pasta_galeria = os.path.join(self.pasta, nome)
        os.makedirs(pasta_galeria, exist_ok=True)

        total = len(imagens)
        baixadas = 0
        for idx, src in enumerate(imagens, 1):
            if self.cancelado:
                raise yt_dlp.utils.DownloadCancelled("Cancelado")
            try:
                r = urllib.request.Request(src, headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                    "Referer": self.url
                })
                with urllib.request.urlopen(r, timeout=25) as resp:
                    dados_img = resp.read()
                ext = os.path.splitext(src.split("?")[0])[1].lower() or ".jpg"
                arq = os.path.join(pasta_galeria, f"{idx:03d}{ext}")
                with open(arq, "wb") as f:
                    f.write(dados_img)
                baixadas += 1
            except Exception:
                continue
            self.progresso.emit(self.item_id, int(idx / total * 100), f"Baixando {idx}/{total}")

        if baixadas == 0:
            raise Exception("Todas as imagens falharam ao baixar.")
        self.concluido.emit(self.item_id, True, pasta_galeria, "")

    def _baixar_nhentai_especifico(self):
        """Scraper dedicado para nhentai — extrai media_id e baixa todas as páginas."""
        self.progresso.emit(self.item_id, 0, "Analisando nhentai...")
        os.makedirs(self.pasta, exist_ok=True)

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        }

        req = urllib.request.Request(self.url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            html = resp.read().decode("utf-8", errors="ignore")

        soup = BeautifulSoup(html, "html.parser")

        titulo = "nhentai_galeria"
        if soup.title and soup.title.string:
            titulo = soup.title.string.replace(" - nhentai", "").strip()
        titulo = re.sub(r'[<>:"/\\|?*]+', "", titulo).strip().rstrip(".")[:80] or "nhentai_galeria"

        media_id = None
        for script in soup.find_all("script"):
            txt = script.string or ""
            if "media_id" in txt:
                m = re.search(r'"media_id"\s*:\s*"(\d+)"', txt)
                if m:
                    media_id = m.group(1)
                    break
        if not media_id:
            og = soup.find("meta", property="og:image")
            if og and og.get("content"):
                m = re.search(r"/galleries/(\d+)", og["content"])
                if m:
                    media_id = m.group(1)
        if not media_id:
            thumb = soup.find("img", id="cover") or soup.find("a", class_="gallery")
            if thumb:
                src = thumb.get("src") or thumb.get("data-src") or ""
                m = re.search(r"/galleries/(\d+)", src)
                if m:
                    media_id = m.group(1)

        if not media_id:
            raise Exception("Não foi possível identificar o media_id da galeria.")

        total_paginas = 0
        paginas = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            m = re.match(rf"^/g/{re.escape(media_id)}/(\d+)/?$", href)
            if m:
                paginas.add(int(m.group(1)))
        if paginas:
            total_paginas = max(paginas)
        else:
            thumbs = soup.find_all("img", class_="lazyload") or soup.select(".thumb-container img")
            total_paginas = len(thumbs) or 1

        ext = "jpg"
        pasta_galeria = os.path.join(self.pasta, f"{titulo} [{media_id}]")
        os.makedirs(pasta_galeria, exist_ok=True)

        baixadas = 0
        for n in range(1, total_paginas + 1):
            if self.cancelado:
                raise yt_dlp.utils.DownloadCancelled("Cancelado")

            img_url = None
            for e in ("jpg", "png", "gif"):
                candidato = f"https://i.nhentai.net/galleries/{media_id}/{n}.{e}"
                try:
                    req_img = urllib.request.Request(candidato, headers={
                        **headers,
                        "Referer": self.url,
                    })
                    with urllib.request.urlopen(req_img, timeout=20) as resp_img:
                        if resp_img.status == 200:
                            dados = resp_img.read()
                            if len(dados) > 500:
                                img_url = candidato
                                ext = e
                                break
                except Exception:
                    continue

            if not img_url:
                continue

            arq = os.path.join(pasta_galeria, f"{n:03d}.{ext}")
            with open(arq, "wb") as f:
                f.write(dados)
            baixadas += 1

            self.progresso.emit(
                self.item_id,
                int(baixadas / total_paginas * 100),
                f"Baixando {baixadas}/{total_paginas}"
            )

        if baixadas == 0:
            raise Exception("Nenhuma imagem foi baixada.")

        self.concluido.emit(self.item_id, True, pasta_galeria, "")

    def _baixar_pornpics(self):
        """Usa scripts/pics-downloader_v1.0.0.py se existir, com fallback para gallery-dl/scraping."""
        self.progresso.emit(self.item_id, 0, "Baixando Pornpics...")
        os.makedirs(self.pasta, exist_ok=True)
        script_path = os.path.join(pasta_aplicativo(), "scripts", "pics-downloader_v1.0.0.py")
        if not getattr(sys, "frozen", False) and os.path.exists(script_path):
            antes = {
                os.path.join(self.pasta, d) for d in os.listdir(self.pasta)
                if os.path.isdir(os.path.join(self.pasta, d))
            }
            for args in (
                [sys.executable, script_path, "--url", self.url, "--dest", self.pasta],
                [sys.executable, script_path, self.url, self.pasta],
            ):
                try:
                    subprocess.run(
                        args, capture_output=True, text=True, check=True,
                        creationflags=subprocess.CREATE_NO_WINDOW
                    )
                    depois = [
                        os.path.join(self.pasta, d) for d in os.listdir(self.pasta)
                        if os.path.isdir(os.path.join(self.pasta, d))
                    ]
                    novas = [p for p in depois if p not in antes]
                    pasta_galeria = max(novas or depois, key=os.path.getmtime) if (novas or depois) else self.pasta
                    self.concluido.emit(self.item_id, True, pasta_galeria, "")
                    return
                except Exception:
                    continue
        self._baixar_galeria_gdl()

    def _baixar_travesticomlocal(self):
        """Baixa galeria de fotos do travesticomlocal via gallery-dl ou scraping com fallback."""
        self.progresso.emit(self.item_id, 0, "Analisando TravestiComLocal...")
        os.makedirs(self.pasta, exist_ok=True)
        try:
            self._baixar_galeria_gdl()
            return
        except Exception:
            pass
        self._baixar_galeria_scraping()

    def _baixar_rule34video(self):
        """Baixa vídeo/mídia do rule34video via yt-dlp com fallback para gallery-dl."""
        self.progresso.emit(self.item_id, 0, "Baixando Rule34Video...")
        titulo_real = self.titulo
        if not titulo_real or titulo_real == "Analisando...":
            titulo_real = f"video_{self.item_id}"
        titulo_limpo = re.sub(r'[<>:"/\\|?*]+', "", titulo_real).strip().rstrip(".")[:150] or f"video_{self.item_id}"
        os.makedirs(self.pasta, exist_ok=True)
        caminho_saida = os.path.join(self.pasta, f"{titulo_limpo}.%(ext)s")
        opcoes = {
            "format": self._montar_formatos(self.qualidade),
            "outtmpl": caminho_saida,
            "quiet": True,
            "no_warnings": True,
            "progress_hooks": [self._hook_progresso()],
            "ffmpeg_location": os.path.join(pasta_aplicativo(), "ffmpeg"),
        }
        try:
            with yt_dlp.YoutubeDL(opcoes) as ydl:
                ydl.download([self.url])
            caminho_final = self._encontrar_arquivo_final(caminho_saida, self.qualidade)
            self._salvar_thumb_cache(caminho_final)
            self.concluido.emit(self.item_id, True, caminho_final, "")
        except Exception:
            self._baixar_galeria_gdl()

    def _montar_formatos(self, q):
        if q == "1080p":
            return "bestvideo[height<=1080]+bestaudio/best[height<=1080]"
        if q == "720p":
            return "bestvideo[height<=720]+bestaudio/best[height<=720]"
        if q == "480p":
            return "bestvideo[height<=480]+bestaudio/best[height<=480]"
        if q == "MP3":
            return "bestaudio/best"
        return "bestvideo+bestaudio/best"

    def _encontrar_arquivo_final(self, caminho_saida, qualidade):
        pasta = os.path.dirname(caminho_saida)
        base = os.path.splitext(os.path.basename(caminho_saida))[0].replace(".%(ext)s", "")
        ext = ".mp3" if qualidade == "MP3" else ".mp4"
        candidato = os.path.join(pasta, f"{base}{ext}")
        if os.path.exists(candidato):
            return candidato
        candidatos = [os.path.join(pasta, n) for n in os.listdir(pasta) if n.startswith(base + ".")]
        return max(candidatos, key=os.path.getmtime) if candidatos else candidato

    def _salvar_thumb_cache(self, caminho_final):
        if not os.path.exists(caminho_final):
            return
        nome_hash = hashlib.md5(caminho_final.encode('utf-8')).hexdigest()
        caminho_cache = os.path.join(pasta_aplicativo(), "Data", "Thumbs", f"{nome_hash}.jpg")
        if os.path.exists(caminho_cache):
            return
        caminho_ffmpeg = os.path.join(pasta_aplicativo(), "ffmpeg", "ffmpeg.exe")
        if os.path.exists(caminho_ffmpeg):
            try:
                comando = [
                    caminho_ffmpeg, "-ss", "00:00:02", "-i", caminho_final,
                    "-vframes", "1",
                    "-vf", "scale=280:200:force_original_aspect_ratio=decrease,pad=280:200:(ow-iw)/2:(oh-ih)/2",
                    "-y", caminho_cache
                ]
                subprocess.run(comando, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            except Exception:
                pass

# ==============================================================================
# 7. CAIXAS DE DIÁLOGO (MODAIS)
# ==============================================================================
class EscolherPastaDestinoDialog(MessageBoxBase):
    """Modal com árvore de pastas em cascata para selecionar destino do download."""
    def __init__(self, pasta_raiz, parent=None):
        super().__init__(parent)
        self.pasta_raiz = pasta_raiz
        if not os.path.isabs(pasta_raiz):
            self.pasta_raiz = os.path.join(pasta_aplicativo(), pasta_raiz)
        self.pasta_escolhida = None

        self.titleLabel = SubtitleLabel(ui('Escolher pasta de destino'), self)
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(CaptionLabel(
            "Selecione uma pasta na estrutura abaixo ou crie uma nova.", self
        ))

        self.tree = QTreeWidget(self)
        self.tree.setHeaderLabels(["Pastas"])
        self.tree.setMinimumHeight(320)
        self.tree.setMinimumWidth(500)
        self._popular_arvore(self.pasta_raiz, None)
        self.viewLayout.addWidget(self.tree)

        linha_botoes = QHBoxLayout()
        self.btn_nova_pasta = PushButton("📁 Nova pasta aqui", self)
        self.btn_nova_pasta.clicked.connect(self._criar_nova_pasta)
        linha_botoes.addWidget(self.btn_nova_pasta)
        linha_botoes.addStretch()
        self.lbl_selecionada = BodyLabel("(nenhuma pasta selecionada)", self)
        linha_botoes.addWidget(self.lbl_selecionada)
        self.viewLayout.addLayout(linha_botoes)

        self.tree.itemSelectionChanged.connect(self._on_selecao)
        self.yesButton.setText(ui('Confirmar'))
        self.cancelButton.setText(ui('Cancelar'))
        self.yesButton.setEnabled(False)
        self.widget.setMinimumWidth(600)

    def _popular_arvore(self, raiz, parent_item):
        try:
            pastas = sorted(
                [d for d in os.listdir(raiz) if os.path.isdir(os.path.join(raiz, d))],
                key=str.lower
            )
        except Exception:
            pastas = []

        for pasta in pastas:
            caminho = os.path.join(raiz, pasta)
            if parent_item is None:
                item = QTreeWidgetItem(self.tree, [pasta])
            else:
                item = QTreeWidgetItem(parent_item, [pasta])
            item.setData(0, Qt.ItemDataRole.UserRole, caminho)

            nivel = 0
            p = parent_item
            while p:
                nivel += 1
                p = p.parent()
            if nivel < 3:
                self._popular_arvore(caminho, item)

    def _on_selecao(self):
        itens = self.tree.selectedItems()
        if itens:
            caminho = itens[0].data(0, Qt.ItemDataRole.UserRole)
            self.pasta_escolhida = caminho
            self.lbl_selecionada.setText(f"📂 {caminho}")
            self.yesButton.setEnabled(True)
        else:
            self.yesButton.setEnabled(False)

    def _criar_nova_pasta(self):
        itens = self.tree.selectedItems()
        if not itens:
            InfoBar.warning(
                title="Atenção", content="Selecione uma pasta pai primeiro.",
                parent=self, duration=1500
            )
            return
        pasta_pai = itens[0].data(0, Qt.ItemDataRole.UserRole)
        nome, ok = pedir_nome_pasta(self)
        if ok and nome.strip():
            nova = os.path.join(pasta_pai, nome.strip())
            try:
                os.makedirs(nova, exist_ok=True)
                item_pai = itens[0]
                novo_item = QTreeWidgetItem(item_pai, [nome.strip()])
                novo_item.setData(0, Qt.ItemDataRole.UserRole, nova)
                item_pai.setExpanded(True)
                InfoBar.success(
                    title="Criada", content=f"Pasta '{nome.strip()}' criada.",
                    parent=self, duration=1500
                )
            except Exception as e:
                InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=2000)


class NovaPastaDialog(MessageBoxBase):
    def __init__(self, parent):
        super().__init__(parent)
        self.viewLayout.addWidget(SubtitleLabel(ui("Nova Pasta"), self))
        self.viewLayout.addWidget(BodyLabel(ui("Nome da nova pasta:"), self))
        self.nome = LineEdit(self)
        self.viewLayout.addWidget(self.nome)
        self.yesButton.setText(ui("Criar"))
        self.cancelButton.setText(ui("Cancelar"))
        self.yesButton.setEnabled(False)
        self.nome.textChanged.connect(self._validar)
        self.widget.setMinimumWidth(360)
        self.nome.setFocus()

    def _validar(self, texto):
        nome = texto.strip()
        self.yesButton.setEnabled(bool(nome) and nome not in (".", "..") and not any(c in nome for c in '/\\:*?"<>|') and not nome.endswith('.'))


def pedir_nome_pasta(parent):
    dialog = NovaPastaDialog(parent.window())
    ok = bool(dialog.exec())
    return dialog.nome.text().strip(), ok

class PropriedadesDialog(MessageBoxBase):
    """Modal para visualizar e editar nome, tags e favorito de um arquivo ou pasta."""
    def __init__(self, caminho, parent_app, parent=None):
        super().__init__(parent)
        self.parent_app = parent_app
        self.caminho_original = caminho
        self.eh_pasta = os.path.isdir(caminho)
        self.eh_raiz = self._eh_pasta_raiz()

        self.titleLabel = SubtitleLabel(ui('Propriedades'), self)
        self.viewLayout.addWidget(self.titleLabel)

        # Nome
        self.viewLayout.addWidget(BodyLabel(ui('Nome:'), self))
        self.entry_nome = LineEdit(self)
        self.entry_nome.setFixedHeight(32)
        self.entry_nome.setText(os.path.basename(caminho))
        if self.eh_raiz:
            self.entry_nome.setEnabled(False)
            self.entry_nome.setToolTip("A pasta raiz não pode ser renomeada.")
        self.viewLayout.addWidget(self.entry_nome)

        # Caminho completo
        self.viewLayout.addWidget(BodyLabel("\nCaminho completo:", self))
        self.lbl_caminho = BodyLabel(caminho, self)
        self.lbl_caminho.setWordWrap(True)
        self.lbl_caminho.setStyleSheet(
            estilo_tema("background-color: #334155; padding: 8px; border-radius: 4px; "
            "color: #94a3b8; font-family: Consolas, monospace;")
        )
        self.viewLayout.addWidget(self.lbl_caminho)

        # Metadados
        info_layout = QHBoxLayout()
        info_layout.setSpacing(15)
        try:
            stat = os.stat(caminho)
            modificado = datetime.fromtimestamp(stat.st_mtime).strftime("%d/%m/%Y %H:%M")
        except Exception:
            modificado = "—"

        if self.eh_pasta:
            stats_pasta = calcular_estatisticas_pasta(caminho)
            tamanho = stats_pasta["tamanho_bytes"]
            qtd_arq = stats_pasta["qtd_arquivos"]
            qtd_sub = stats_pasta["qtd_pastas"]
        else:
            try:
                tamanho = os.stat(caminho).st_size
            except Exception:
                tamanho = 0
            qtd_arq = None
            qtd_sub = None

        tipo_txt = "Pasta" if self.eh_pasta else self._detectar_tipo(caminho)
        self.lbl_tipo = BodyLabel(f"Tipo: {tipo_txt}", self)
        self.lbl_tamanho = BodyLabel(f"Tamanho em disco: {formatar_bytes(tamanho)}", self)
        self.lbl_mod = BodyLabel(f"Modificado: {modificado}", self)
        info_layout.addWidget(self.lbl_tipo)
        info_layout.addWidget(self.lbl_tamanho)
        info_layout.addWidget(self.lbl_mod)
        self.viewLayout.addLayout(info_layout)

        if self.eh_pasta:
            self.lbl_qtd_arquivos = BodyLabel(
                f"Contém: {qtd_arq} arquivo(s) • {qtd_sub} subpasta(s)", self
            )
            self.lbl_qtd_arquivos.setStyleSheet(estilo_tema("color: #94a3b8;"))
            self.viewLayout.addWidget(self.lbl_qtd_arquivos)

        # Tags
        self.viewLayout.addWidget(BodyLabel("\nTags (separadas por vírgula):", self))
        self.entry_tags = LineEdit(self)
        self.entry_tags.setFixedHeight(32)
        self.entry_tags.setPlaceholderText("ex: filme, ação, 2024")
        self.entry_tags.setText(", ".join(self._ler_tags()))
        self.viewLayout.addWidget(self.entry_tags)

        # Favorito
        self.chk_favorito = CheckBox(ui('Marcar como favorito'), self)
        self.chk_favorito.setChecked(self._ler_favorito())
        self.viewLayout.addWidget(self.chk_favorito)

        self.yesButton.setText(ui('Salvar'))
        self.cancelButton.setText(ui('Cancelar'))
        self.widget.setMinimumWidth(520)

    def _eh_pasta_raiz(self):
        if not self.eh_pasta:
            return False
        caminho_norm = os.path.normpath(self.caminho_original).lower()
        for raiz in pastas_raiz_biblioteca(self.parent_app.config):
            if os.path.normpath(raiz).lower() == caminho_norm:
                return True
        return False
    
    
    def _detectar_tipo(self, caminho):
        ext = os.path.splitext(caminho)[1].lower()
        if ext in ['.mp4', '.mkv', '.avi', '.mov', '.webm']:
            return "Vídeo"
        if ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']:
            return "Foto"
        if ext in ['.mp3', '.wav', '.ogg', '.m4a', '.flac']:
            return "Áudio"
        return "Arquivo"

    def _ler_tags(self):
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT tags FROM midias WHERE caminho = ?", (self.caminho_original,))
            row = cursor.fetchone()
            conn.close()
            if row and row[0]:
                return [t.strip() for t in row[0].split(",") if t.strip()]
        except Exception:
            pass
        return []

    def _ler_favorito(self):
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT favorito FROM midias WHERE caminho = ?", (self.caminho_original,))
            row = cursor.fetchone()
            conn.close()
            if row:
                return bool(row[0])
        except Exception:
            pass
        return False

    def salvar(self):
        novo_nome = self.entry_nome.text().strip()
        if not novo_nome:
            InfoBar.warning(
                title="Nome vazio", content="O nome não pode ficar vazio.",
                parent=self, duration=2000
            )
            return False

        caminho_final = self.caminho_original
        if novo_nome != os.path.basename(self.caminho_original) and not self.eh_raiz:
            dir_atual = os.path.dirname(self.caminho_original)
            novo_caminho = os.path.join(dir_atual, novo_nome)
            if (os.path.exists(novo_caminho) and
                    os.path.normpath(novo_caminho).lower() != os.path.normpath(self.caminho_original).lower()):
                InfoBar.error(
                    title="Conflito", content="Já existe um item com esse nome.",
                    parent=self, duration=2500
                )
                return False
            try:
                os.rename(self.caminho_original, novo_caminho)
                caminho_final = novo_caminho
                self._atualizar_caminho_no_banco(self.caminho_original, novo_caminho, novo_nome)
            except Exception as e:
                InfoBar.error(title="Erro ao renomear", content=str(e), parent=self, duration=3000)
                return False
        elif self.eh_raiz and novo_nome != os.path.basename(self.caminho_original):
            InfoBar.warning(
                title="Ação bloqueada",
                content="A pasta raiz não pode ser renomeada por aqui.",
                parent=self, duration=2500
            )

        tags_txt = self.entry_tags.text().strip()
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM midias WHERE caminho = ?", (caminho_final,))
            if not cursor.fetchone():
                nome_base = os.path.splitext(os.path.basename(caminho_final))[0]
                tipo = "pasta" if self.eh_pasta else self._detectar_tipo(caminho_final).lower()
                tamanho = (
                    os.path.getsize(caminho_final)
                    if os.path.exists(caminho_final) and not self.eh_pasta else 0
                )
                cursor.execute(
                    "INSERT INTO midias (caminho, nome, tipo, tamanho, tags, favorito) VALUES (?, ?, ?, ?, ?, ?)",
                    (caminho_final, nome_base, tipo, tamanho, tags_txt, 1 if self.chk_favorito.isChecked() else 0)
                )
            else:
                cursor.execute(
                    "UPDATE midias SET tags = ?, favorito = ?, nome = ? WHERE caminho = ?",
                    (tags_txt, 1 if self.chk_favorito.isChecked() else 0,
                     os.path.splitext(os.path.basename(caminho_final))[0], caminho_final)
                )
            conn.commit()
            conn.close()
        except Exception as e:
            InfoBar.error(title="Erro ao salvar", content=str(e), parent=self, duration=3000)
            return False

        return True

    def _atualizar_caminho_no_banco(self, caminho_antigo, caminho_novo, novo_nome):
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            if self.eh_pasta:
                cursor.execute(
                    "SELECT caminho FROM midias WHERE caminho LIKE ?",
                    (caminho_antigo + os.sep + "%",)
                )
                for (filho,) in cursor.fetchall():
                    novo_filho = caminho_novo + filho[len(caminho_antigo):]
                    cursor.execute("UPDATE midias SET caminho = ? WHERE caminho = ?", (novo_filho, filho))
            nome_sem_ext = novo_nome if self.eh_pasta else os.path.splitext(novo_nome)[0]
            cursor.execute(
                "UPDATE midias SET caminho = ?, nome = ? WHERE caminho = ?",
                (caminho_novo, nome_sem_ext, caminho_antigo)
            )
            cursor.execute(
                "UPDATE pastas_ocultas SET caminho = ? WHERE caminho = ?",
                (caminho_novo, caminho_antigo)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Erro ao atualizar caminho no banco: {e}")


class RenomearDialog(MessageBoxBase):
    """Modal rápido para renomear arquivo ou pasta."""
    def __init__(self, caminho, parent=None):
        super().__init__(parent)
        self.caminho = caminho
        self.novo_caminho = None
        self.titleLabel = SubtitleLabel(ui('Renomear'), self)
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(BodyLabel(f"Item: {os.path.basename(caminho)}", self))
        self.viewLayout.addWidget(BodyLabel("\nNovo nome:", self))
        self.entry_nome = LineEdit(self)
        self.entry_nome.setText(os.path.basename(caminho))
        self.entry_nome.setFixedHeight(32)
        self.viewLayout.addWidget(self.entry_nome)
        self.yesButton.setText(ui('Renomear'))
        self.cancelButton.setText(ui('Cancelar'))
        self.widget.setMinimumWidth(450)

    def validar(self):
        novo = self.entry_nome.text().strip()
        if not novo:
            InfoBar.warning(
                title="Nome vazio", content="O nome não pode ficar vazio.",
                parent=self, duration=1500
            )
            return False
        if re.search(r'[<>:"/\\|?*]', novo):
            InfoBar.error(
                title="Nome inválido",
                content="Caracteres proibidos: <>:\"/\\|?*",
                parent=self, duration=2000
            )
            return False
        dir_atual = os.path.dirname(self.caminho)
        novo_caminho = os.path.join(dir_atual, novo)
        if (os.path.exists(novo_caminho) and
                os.path.normpath(novo_caminho).lower() != os.path.normpath(self.caminho).lower()):
            InfoBar.error(
                title="Conflito", content="Já existe um item com esse nome.",
                parent=self, duration=2000
            )
            return False
        self.novo_caminho = novo_caminho
        return True


class EditarTagsDialog(MessageBoxBase):
    """Modal rápido para editar tags de um único item."""
    def __init__(self, caminho, parent_app, parent=None):
        super().__init__(parent)
        self.caminho = caminho
        self.parent_app = parent_app
        self.titleLabel = SubtitleLabel(ui('Editar Tags'), self)
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(BodyLabel(f"Item: {os.path.basename(caminho)}", self))
        self.viewLayout.addWidget(BodyLabel("\nTags (separadas por vírgula):", self))
        self.entry_tags = LineEdit(self)
        self.entry_tags.setFixedHeight(32)
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT tags FROM midias WHERE caminho = ?", (caminho,))
            row = cursor.fetchone()
            conn.close()
            self.entry_tags.setText(row[0] if row and row[0] else "")
        except Exception:
            pass
        self.viewLayout.addWidget(self.entry_tags)
        self.yesButton.setText(ui('Salvar'))
        self.cancelButton.setText(ui('Cancelar'))
        self.widget.setMinimumWidth(450)


class EditarTagsLoteDialog(MessageBoxBase):
    """Modal para editar tags de múltiplos itens selecionados simultaneamente."""
    def __init__(self, caminhos, parent_app, parent=None):
        super().__init__(parent)
        self.caminhos = caminhos
        self.parent_app = parent_app
        self.titleLabel = SubtitleLabel(f"Editar tags de {len(caminhos)} itens", self)
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(BodyLabel(ui('Modo:'), self))
        self.combo_modo = ComboBox(self)
        self.combo_modo.addItems([
            "Substituir todas as tags",
            "Adicionar às tags existentes",
            "Remover tags específicas"
        ])
        self.viewLayout.addWidget(self.combo_modo)
        self.viewLayout.addWidget(BodyLabel("\nTags (separadas por vírgula):", self))
        self.entry_tags = LineEdit(self)
        self.entry_tags.setPlaceholderText("ex: filme, ação, 2024")
        self.viewLayout.addWidget(self.entry_tags)
        self.yesButton.setText(ui('Aplicar'))
        self.cancelButton.setText(ui('Cancelar'))
        self.widget.setMinimumWidth(500)

    def salvar(self):
        tags_txt = self.entry_tags.text().strip()
        modo = self.combo_modo.currentIndex()
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            for caminho in self.caminhos:
                if modo == 0:  # Substituir
                    cursor.execute("UPDATE midias SET tags = ? WHERE caminho = ?", (tags_txt, caminho))
                elif modo == 1:  # Adicionar
                    cursor.execute("SELECT tags FROM midias WHERE caminho = ?", (caminho,))
                    row = cursor.fetchone()
                    atuais = row[0] if row and row[0] else ""
                    novas = f"{atuais}, {tags_txt}" if atuais else tags_txt
                    cursor.execute("UPDATE midias SET tags = ? WHERE caminho = ?", (novas, caminho))
                elif modo == 2:  # Remover
                    cursor.execute("SELECT tags FROM midias WHERE caminho = ?", (caminho,))
                    row = cursor.fetchone()
                    if row and row[0]:
                        tags_remover = {t.strip().lower() for t in tags_txt.split(",")}
                        atuais = [t.strip() for t in row[0].split(",") if t.strip()]
                        novas = ", ".join(t for t in atuais if t.lower() not in tags_remover)
                        cursor.execute("UPDATE midias SET tags = ? WHERE caminho = ?", (novas, caminho))
            conn.commit()
            conn.close()
            InfoBar.success(
                title="Tags atualizadas",
                content=f"{len(self.caminhos)} itens atualizados.",
                parent=self, duration=1500
            )
        except Exception as e:
            InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=2500)


class FiltrosTagsDialog(MessageBoxBase):
    """Modal com tabela interativa de tags, busca inteligente e ordenação."""
    def __init__(self, parent_app, parent=None):
        super().__init__(parent)
        self.parent_app = parent_app
        self._todas_tags = []

        self.titleLabel = SubtitleLabel(ui('Filtros de Tags'), self)
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(CaptionLabel(
            "Tags 'Automáticas' são geradas pelo tipo do arquivo (vídeo/foto/áudio). "
            "Tags 'Editáveis' são definidas pelo usuário.", self
        ))

        # Linha de busca
        linha_busca = QHBoxLayout()
        ic_busca = IconWidget(FluentIcon.SEARCH, self)
        ic_busca.setFixedSize(18, 18)
        linha_busca.addWidget(ic_busca)
        self.entry_busca = LineEdit(self)
        self.entry_busca.setPlaceholderText("Buscar tag (ex: 'mar' encontra 'mario', 'marvel', 'marte'...)")
        self.entry_busca.setFixedHeight(36)
        self.entry_busca.textChanged.connect(self._atualizar_tabela)
        linha_busca.addWidget(self.entry_busca, stretch=1)
        self.viewLayout.addLayout(linha_busca)

        # Linha de ordenação
        linha_ordem = QHBoxLayout()
        linha_ordem.addWidget(BodyLabel(ui('Ordenar por:'), self))
        self.combo_ordem = ComboBox(self)
        self.combo_ordem.addItems([
            "Alfabética (A → Z)",
            "Mais populosa → Menos populosa",
            "Menos populosa → Mais populosa",
            "Mais nova → Mais antiga",
            "Mais antiga → Mais nova",
        ])
        self.combo_ordem.setCurrentIndex(1)
        self.combo_ordem.currentIndexChanged.connect(self._atualizar_tabela)
        linha_ordem.addWidget(self.combo_ordem, stretch=1)
        self.viewLayout.addLayout(linha_ordem)

        # Tabela
        self.tabela = TableWidget(self)
        self.tabela.setColumnCount(4)
        self.tabela.setHorizontalHeaderLabels(["Tag", "Qtd.", "Tipo", "Arquivos (amostra)"])
        self.tabela.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tabela.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.tabela.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tabela.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tabela.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tabela.setColumnWidth(0, 200)
        self.tabela.setMinimumHeight(320)
        self.tabela.itemSelectionChanged.connect(self._on_selecao_mudou)
        self.tabela.doubleClicked.connect(lambda: self.accept())
        self.viewLayout.addWidget(self.tabela)

        self.lbl_info = CaptionLabel("", self)
        self.viewLayout.addWidget(self.lbl_info)

        self.yesButton.setText(ui('Aplicar Filtro'))
        self.cancelButton.setText(ui('Cancelar'))
        self.yesButton.setEnabled(False)

        self.widget.setMinimumWidth(780)
        self.widget.setMinimumHeight(580)

        self._carregar_dados()
        self._atualizar_tabela()

    def _carregar_dados(self):
        tags_data = {}
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            if (self.parent_app
                    and not self.parent_app.mostrar_ocultos_global
                    and not self.parent_app.mostrar_ocultos_local):
                cursor.execute("SELECT caminho, nome, tipo, tags FROM midias WHERE oculto = 0")
            else:
                cursor.execute("SELECT caminho, nome, tipo, tags FROM midias")
            registros = cursor.fetchall()
            conn.close()
        except Exception as e:
            print(f"Erro ao carregar tags: {e}")
            registros = []

        for caminho, nome, tipo, tags_str in registros:
            if tipo:
                chave_auto = tipo.lower()
                if chave_auto not in tags_data:
                    tags_data[chave_auto] = {
                        "nome": chave_auto.capitalize(),
                        "qtd": 0,
                        "tipo": "Automática",
                        "arquivos": [],
                        "data_recente": 0,
                    }
                tags_data[chave_auto]["qtd"] += 1
                if len(tags_data[chave_auto]["arquivos"]) < 5:
                    tags_data[chave_auto]["arquivos"].append(nome or "")
                try:
                    mtime = os.path.getmtime(caminho) if os.path.exists(caminho) else 0
                except Exception:
                    mtime = 0
                if mtime > tags_data[chave_auto]["data_recente"]:
                    tags_data[chave_auto]["data_recente"] = mtime

            if tags_str:
                for raw_tag in tags_str.split(","):
                    tag = raw_tag.strip()
                    if not tag:
                        continue
                    chave = tag.lower()
                    if chave not in tags_data:
                        tags_data[chave] = {
                            "nome": tag,
                            "qtd": 0,
                            "tipo": "Editável",
                            "arquivos": [],
                            "data_recente": 0,
                        }
                    tags_data[chave]["qtd"] += 1
                    if len(tags_data[chave]["arquivos"]) < 5:
                        tags_data[chave]["arquivos"].append(nome or "")
                    try:
                        mtime = os.path.getmtime(caminho) if os.path.exists(caminho) else 0
                    except Exception:
                        mtime = 0
                    if mtime > tags_data[chave]["data_recente"]:
                        tags_data[chave]["data_recente"] = mtime

        self._todas_tags = list(tags_data.values())

    def _score_termo_isolado(self, tag_data, termo):
        if not termo:
            return 0
        termo_l = termo.lower()
        score = 0
        padrao = re.compile(r'(?:^|[\s_\-\.])' + re.escape(termo_l) + r'(?:[\s_\-\.]|$)')
        for nome_arq in tag_data["arquivos"]:
            nome_l = (nome_arq or "").lower()
            if padrao.search(nome_l):
                score += 3
            elif termo_l in nome_l:
                score += 1
        nome_tag_l = tag_data["nome"].lower()
        if padrao.search(nome_tag_l):
            score += 2
        elif termo_l in nome_tag_l:
            score += 1
        return score

    def _atualizar_tabela(self):
        termo = self.entry_busca.text().strip().lower()
        ordem_idx = self.combo_ordem.currentIndex()

        filtradas = [
            t for t in self._todas_tags
            if (not termo) or (termo in t["nome"].lower())
        ]
        for t in filtradas:
            t["_score"] = self._score_termo_isolado(t, termo)

        if ordem_idx == 0:
            filtradas.sort(key=lambda t: (-t["_score"], t["nome"].lower()))
        elif ordem_idx == 1:
            filtradas.sort(key=lambda t: (-t["_score"], -t["qtd"], t["nome"].lower()))
        elif ordem_idx == 2:
            filtradas.sort(key=lambda t: (-t["_score"], t["qtd"], t["nome"].lower()))
        elif ordem_idx == 3:
            filtradas.sort(key=lambda t: (-t["_score"], -t["data_recente"], t["nome"].lower()))
        elif ordem_idx == 4:
            filtradas.sort(key=lambda t: (-t["_score"], t["data_recente"], t["nome"].lower()))

        self.tabela.setRowCount(len(filtradas))
        for row, tag in enumerate(filtradas):
            item_tag = QTableWidgetItem(tag["nome"])
            item_tag.setData(Qt.ItemDataRole.UserRole, tag["nome"])
            self.tabela.setItem(row, 0, item_tag)

            item_qtd = QTableWidgetItem(str(tag["qtd"]))
            item_qtd.setTextAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
            self.tabela.setItem(row, 1, item_qtd)

            item_tipo = QTableWidgetItem(tag["tipo"])
            item_tipo.setTextAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
            self.tabela.setItem(row, 2, item_tipo)

            amostra = ", ".join(tag["arquivos"][:3])
            if len(tag["arquivos"]) > 3:
                resto = len(tag["arquivos"]) - 3
                amostra += f"  (+{resto} outro{'s' if resto > 1 else ''})"
            self.tabela.setItem(row, 3, QTableWidgetItem(amostra))

        self.lbl_info.setText(f"{len(filtradas)} tag(s) encontrada(s) de {len(self._todas_tags)} total")

    def _on_selecao_mudou(self):
        tem_selecao = len(self.tabela.selectionModel().selectedRows()) > 0
        self.yesButton.setEnabled(tem_selecao)

    def tag_selecionada(self):
        rows = self.tabela.selectionModel().selectedRows()
        if not rows:
            return None
        item = self.tabela.item(rows[0].row(), 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None



class LogsDialog(MessageBoxBase):
    """Modal para visualização e limpeza do arquivo de log."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_app = parent
        self.titleLabel = SubtitleLabel(ui('Logs do Sistema'), self)
        self.viewLayout.addWidget(self.titleLabel)

        self.texto_logs = TextEdit(self)
        self.texto_logs.setReadOnly(True)
        self.texto_logs.setFixedHeight(400)
        self.texto_logs.setStyleSheet(
            estilo_tema("TextEdit { background-color: #1e293b; color: #f8fafc; "
            "font-family: Consolas, monospace; font-size: 10px; "
            "border: 1px solid #334155; border-radius: 4px; padding: 10px; }")
        )
        self.carregar_logs()
        self.viewLayout.addWidget(self.texto_logs)

        self.btn_limpar = PushButton(FluentIcon.DELETE, ui('Limpar Logs'), self)
        self.btn_limpar.clicked.connect(self.limpar_logs)
        self.viewLayout.addWidget(self.btn_limpar)
        self.widget.setMinimumWidth(700)
        self.widget.setMinimumHeight(500)

    def carregar_logs(self):
        try:
            with open(self.parent_app.caminho_log, "r", encoding="utf-8") as f:
                conteudo = f.read()
            self.texto_logs.setPlainText(conteudo if conteudo else "Nenhum log registrado.")
            scrollbar = self.texto_logs.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
        except Exception as e:
            self.texto_logs.setPlainText(f"Erro ao carregar logs: {e}")

    def limpar_logs(self):
        try:
            with open(self.parent_app.caminho_log, "w", encoding="utf-8") as f:
                f.write("")
            self.texto_logs.setPlainText("Logs limpos.")
            InfoBar.success(
                title=ui('Sucesso'), content="Logs limpos com sucesso!",
                parent=self, position=InfoBarPosition.BOTTOM, duration=2000
            )
        except Exception as e:
            InfoBar.error(
                title=ui('Erro'), content=f"Erro ao limpar logs: {e}",
                parent=self, position=InfoBarPosition.BOTTOM, duration=3000
            )


class SobreDialog(MessageBoxBase):
    """Modal com informações da versão e changelog."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_app = parent
        self.titleLabel = SubtitleLabel(f"Guido Downloader v{VERSAO}", self)
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(BodyLabel(
            "\nSeu gerenciador de mídia portable.\nBaixe vídeos e galerias de imagens com facilidade.\n", self
        ))
        info_text = (
            f"Modo: PORTABLE\nPasta base: {pasta_aplicativo()}\n"
            f"Backend: Python + PyQt6 + Fluent-Widgets\n"
            f"Download: yt-dlp + gallery-dl\nBanco de dados: SQLite"
        ).strip()
        self.lbl_info = BodyLabel(info_text, self)
        self.lbl_info.setStyleSheet(estilo_tema("color: #94a3b8;"))
        self.viewLayout.addWidget(self.lbl_info)

        self.viewLayout.addWidget(BodyLabel("\nChangelog:", self))
        self.texto_changelog = TextEdit(self)
        self.texto_changelog.setReadOnly(True)
        self.texto_changelog.setFixedHeight(200)
        self.texto_changelog.setStyleSheet(
            estilo_tema("TextEdit { background-color: #1e293b; color: #f8fafc; font-size: 9px; "
            "border: 1px solid #334155; border-radius: 4px; padding: 10px; }")
        )
        caminho_changelog = os.path.join(pasta_aplicativo(), "changelog.txt")
        try:
            with open(caminho_changelog, "r", encoding="utf-8") as f:
                self.texto_changelog.setPlainText(f.read())
        except Exception:
            self.texto_changelog.setPlainText("Não foi possível carregar o changelog.")
        self.viewLayout.addWidget(self.texto_changelog)
        self.widget.setMinimumWidth(600)
        self.widget.setMinimumHeight(600)

class IdiomaInicialDialog(QDialog):
    """Janela modal exibida na primeira execução para escolher o idioma do aplicativo."""

    def __init__(self, idioma_atual="pt", parent=None):
        super().__init__(parent)
        self._codigos = list(IDIOMAS_DISPONIVEIS.keys())
        codigo_inicial = idioma_atual if idioma_atual in IDIOMAS_DISPONIVEIS else "pt"

        self.setWindowTitle(t("idioma_modal_titulo", {"idioma": codigo_inicial}))
        self.setModal(True)
        self.setFixedSize(460, 230)
        self.setStyleSheet(estilo_tema("""
            QDialog {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
            }
        """))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(10)

        self.titleLabel = SubtitleLabel(t("idioma_modal_titulo", {"idioma": codigo_inicial}), self)
        layout.addWidget(self.titleLabel)

        self.lbl_subtitulo = CaptionLabel(t("idioma_modal_subtitulo", {"idioma": codigo_inicial}), self)
        self.lbl_subtitulo.setWordWrap(True)
        layout.addWidget(self.lbl_subtitulo)

        layout.addSpacing(4)
        self.lbl_campo = BodyLabel(t("idioma_label", {"idioma": codigo_inicial}), self)
        layout.addWidget(self.lbl_campo)

        self.combo_idioma = ComboBox(self)
        for cod in self._codigos:
            self.combo_idioma.addItem(IDIOMAS_DISPONIVEIS[cod])
        self.combo_idioma.setCurrentIndex(self._codigos.index(codigo_inicial))
        self.combo_idioma.currentIndexChanged.connect(self._ao_trocar_idioma)
        layout.addWidget(self.combo_idioma)

        layout.addStretch(1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)
        self.yesButton = PrimaryPushButton(t("idioma_modal_confirmar", {"idioma": codigo_inicial}), self)
        self.yesButton.setMinimumWidth(130)
        self.yesButton.clicked.connect(self.accept)
        btn_layout.addWidget(self.yesButton)
        layout.addLayout(btn_layout)

    def _ao_trocar_idioma(self, index):
        if 0 <= index < len(self._codigos):
            cfg_temp = {"idioma": self._codigos[index]}
            self.setWindowTitle(t("idioma_modal_titulo", cfg_temp))
            self.titleLabel.setText(t("idioma_modal_titulo", cfg_temp))
            self.lbl_subtitulo.setText(t("idioma_modal_subtitulo", cfg_temp))
            self.lbl_campo.setText(t("idioma_label", cfg_temp))
            self.yesButton.setText(t("idioma_modal_confirmar", cfg_temp))

    def idioma_escolhido(self) -> str:
        idx = self.combo_idioma.currentIndex()
        if 0 <= idx < len(self._codigos):
            return self._codigos[idx]
        return "pt"


# Component installer. GitHub release asset digests are required; VLC uses its
# publisher SHA-256 sidecar. Never execute an unverified downloaded archive.
COMPONENTS = {
    'Deno': ('denoland/deno', 'deno-x86_64-pc-windows-msvc.zip', 'tools/deno.exe'),
    'yt-dlp': ('yt-dlp/yt-dlp', 'yt-dlp.exe', 'tools/yt-dlp.exe'),
    'gallery-dl': ('mikf/gallery-dl', 'gallery-dl.exe', 'tools/gallery-dl.exe'),
    'FFmpeg': ('GyanD/codexffmpeg', 'ffmpeg-release-essentials.zip', 'ffmpeg/ffmpeg.exe'),
    'aria2': ('aria2/aria2', 'aria2-1.37.0-win-64bit-build1.zip', 'aria2c.exe'),
    'VLC': (None, 'vlc-3.0.24-win64.zip', 'vlc_embedded/libvlc.dll'),
}
_UI_CATALOG.update({'Componentes':('Components','Componentes'),'Instalar / reparar componentes':('Install / repair components','Instalar / reparar componentes'),'Atualizar ferramentas':('Update tools','Actualizar herramientas'),'Preparando componentes':('Preparing components','Preparando componentes'),'Fechar':('Close','Cerrar'),'Componentes ausentes. Instalar agora?':('Missing components. Install now?','Faltan componentes. ¿Instalar ahora?')})

def component_present(name):
    root=Path(pasta_aplicativo())
    paths=[COMPONENTS[name][2]]
    if name=='FFmpeg': paths+=['ffmpeg/ffprobe.exe']
    if name=='VLC': paths+=['vlc_embedded/libvlccore.dll','vlc_embedded/plugins']
    if not all((root/p).exists() for p in paths): return False
    if name == 'Deno':
        try:
            validate_deno(root / paths[0])
        except (OSError, RuntimeError, subprocess.SubprocessError):
            return False
    return True

def validate_deno(path):
    # Inspect PE machine before execution to avoid Windows architecture dialogs.
    with path.open('rb') as f:
        if f.read(2) != b'MZ': raise RuntimeError('Invalid Deno executable')
        f.seek(60); offset = int.from_bytes(f.read(4), 'little')
        f.seek(offset)
        if f.read(4) != b'PE\x00\x00' or f.read(2) != b'\x64\x86':
            raise RuntimeError('Deno must be Windows x64 (AMD64)')
    result = subprocess.run([str(path), '--version'], capture_output=True, text=True,
                            encoding='utf-8', errors='replace', timeout=10,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), check=True)
    if not result.stdout.startswith('deno '): raise RuntimeError('Deno version check failed')
    return result.stdout.splitlines()[0]

def fetch_bytes(url):
    if not url.startswith('https://'): raise RuntimeError('HTTPS required')
    req=urllib.request.Request(url,headers={'User-Agent':'GuidoDownloader/1.0.0'})
    with urllib.request.urlopen(req,timeout=30) as r: return r.read(8*1024*1024)

def component_catalog():
    # Local override is explicitly managed by the user; bundled catalog is fallback.
    local = Path(pasta_aplicativo()) / 'components.json'
    bundled = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent)) / 'components.json'
    data = json.loads((local if local.is_file() else bundled).read_text(encoding='utf-8'))
    if data.get('schema') != 1: raise RuntimeError('Unsupported component catalog')
    return data['components']

def checksum_from_text(payload, asset=None):
    lines = payload.decode('utf-8-sig').splitlines()
    for line in lines:
        m = re.fullmatch(r'\s*([a-fA-F0-9]{64})(?:\s+\*?(.+?))?\s*', line)
        if m and (not asset or not m.group(2) or m.group(2) == asset):
            return m.group(1)
    raise RuntimeError('SHA-256 unavailable for ' + str(asset or 'archive'))

def component_asset(name):
    entry = component_catalog()[name]
    if 'url' in entry:
        url = entry['url']
        return url, entry.get('sha256') or checksum_from_text(fetch_bytes(entry['checksum_url']), url.rsplit('/',1)[-1])
    release = json.loads(fetch_bytes(entry['api']))
    assets = release.get('assets', [])
    for filename in entry['assets']:
        asset = next((a for a in assets if a['name'] == filename), None)
        if not asset: continue
        url = asset['browser_download_url']
        digest = (asset.get('digest') or '').removeprefix('sha256:')
        if re.fullmatch('[0-9a-fA-F]{64}', digest): return url, digest
        for sidecar in assets:
            if sidecar['name'].lower() in (filename.lower()+'.sha256', filename.lower()+'.sha256sum', 'sha256sums', 'sha256sums.txt', 'checksums.txt', 'sha256sum.txt'):
                try: return url, checksum_from_text(fetch_bytes(sidecar['browser_download_url']), filename)
                except (ValueError, RuntimeError): continue
        raise RuntimeError('Publisher SHA-256 unavailable: '+name)
    raise RuntimeError('Release asset not found: '+name+'; assets: '+', '.join(a['name'] for a in assets))

def install_component(name, progress):
    root=Path(pasta_aplicativo()); url,digest=component_asset(name)
    if not url.startswith('https://'): raise RuntimeError('HTTPS required')
    if not re.fullmatch('[0-9a-fA-F]{64}',digest): raise RuntimeError('Invalid SHA-256')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp=Path(tmp); payload=tmp/'payload'; h=hashlib.sha256()
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'GuidoDownloader/1.0.0'}),timeout=45) as r, payload.open('wb') as f:
            total=int(r.headers.get('Content-Length') or 0); n=0
            while True:
                chunk=r.read(262144)
                if not chunk: break
                n+=len(chunk)
                if n>1024**3: raise RuntimeError('Download too large')
                h.update(chunk); f.write(chunk); progress(min(90,int(n*90/total)) if total else 0)
        if h.hexdigest().lower()!=digest.lower(): raise RuntimeError('SHA-256 mismatch')
        if name in ('yt-dlp','gallery-dl'):
            dest=root/COMPONENTS[name][2]; dest.parent.mkdir(exist_ok=True); os.replace(payload,dest)
        else:
            stage=tmp/'stage'; stage.mkdir()
            with zipfile.ZipFile(payload) as z:
                if sum(i.file_size for i in z.infolist())>2*1024**3: raise RuntimeError('Archive too large')
                for i in z.infolist():
                    p=Path(i.filename.replace('\\','/'))
                    if p.is_absolute() or '..' in p.parts or ':' in i.filename or (i.external_attr>>16)&0o170000==0o120000: raise RuntimeError('Unsafe archive')
                z.extractall(stage)
            target={'FFmpeg':'ffmpeg.exe','aria2':'aria2c.exe','VLC':'libvlc.dll','Deno':'deno.exe'}[name]
            found=list(stage.rglob(target))
            if len(found)!=1: raise RuntimeError('Unexpected archive layout')
            if name=='aria2': os.replace(found[0],root/target)
            elif name=='Deno':
                validate_deno(found[0])
                dest=root/COMPONENTS[name][2]; dest.parent.mkdir(exist_ok=True)
                os.replace(found[0],dest)
            else:
                src=found[0].parent
                if name=='FFmpeg' and not (src/'ffprobe.exe').is_file(): raise RuntimeError('FFprobe missing')
                if name=='VLC' and not ((src/'plugins').is_dir() and (src/'libvlccore.dll').is_file()): raise RuntimeError('VLC incomplete')
                dest=root/('ffmpeg' if name=='FFmpeg' else 'vlc_embedded'); backup=tmp/'backup'
                if dest.exists(): os.replace(dest,backup)
                try: os.replace(src,dest)
                except Exception:
                    if backup.exists(): os.replace(backup,dest)
                    raise
        progress(100)

class ComponentWorker(QThread):
    progress=pyqtSignal(str,int)
    result=pyqtSignal(str,str)
    def __init__(self,names,parent=None): super().__init__(parent); self.names=names
    def run(self):
        for name in self.names:
            try:
                install_component(name,lambda p:self.progress.emit(name,p))
                self.result.emit(name,'OK')
            except Exception as e:
                logging.getLogger(__name__).exception('Component %s',name)
                self.result.emit(name,str(e))

_UI_CATALOG.update({
    'Aguardando': ('Waiting','En espera'), 'Instalado': ('Installed','Instalado'),
    'Falhou': ('Failed','Error'), 'Baixando / verificando': ('Downloading / verifying','Descargando / verificando'),
    'Tentar novamente': ('Retry failed','Reintentar'), 'Ver detalhes': ('View details','Ver detalles'),
    'Continuar': ('Continue','Continuar'), 'Progresso geral': ('Overall progress','Progreso general'),
    'Obtendo componentes de fontes oficiais ou autorizadas.': ('Fetching components from official or authorized sources.','Obteniendo componentes de fuentes oficiales o autorizadas.')})

class ComponentDialog(QDialog):
    def __init__(self,names,parent=None):
        super().__init__(parent)
        self.setWindowTitle(ui('Preparando componentes')); self.resize(600,470)
        layout=QVBoxLayout(self); self.rows={}; self.errors={}; self.completed=set()
        layout.addWidget(SubtitleLabel(ui('Preparando componentes'),self))
        layout.addWidget(BodyLabel(ui('Obtendo componentes de fontes oficiais ou autorizadas.'),self))
        for name in names:
            label=BodyLabel(name+' — '+ui('Aguardando'),self)
            bar=ProgressBar(self); bar.setRange(0,100)
            layout.addWidget(label); layout.addWidget(bar); self.rows[name]=(label,bar)
        self.summary=BodyLabel('',self); layout.addWidget(self.summary)
        self.overall=ProgressBar(self); self.overall.setRange(0,100); layout.addWidget(self.overall)
        buttons=QHBoxLayout(); layout.addLayout(buttons)
        self.retry=PrimaryPushButton(ui('Tentar novamente'),self); self.retry.clicked.connect(self.retry_failed); buttons.addWidget(self.retry)
        self.details=PushButton(ui('Ver detalhes'),self); self.details.clicked.connect(self.show_details); buttons.addWidget(self.details)
        self.close_button=PushButton(ui('Continuar'),self); self.close_button.clicked.connect(self.accept); buttons.addWidget(self.close_button)
        self.start_worker(names)
    def start_worker(self,names):
        for button in (self.retry,self.details,self.close_button): button.setEnabled(False)
        for name in names:
            self.errors.pop(name,None); self.rows[name][1].setValue(0)
            self.rows[name][0].setText(name+' — '+ui('Aguardando'))
        self.worker=ComponentWorker(list(names),self)
        self.worker.progress.connect(self.update_progress); self.worker.result.connect(self.update_result)
        self.worker.finished.connect(self.finished_worker); self.refresh_summary(); self.worker.start()
    def refresh_summary(self):
        self.summary.setText(ui('Progresso geral')+f' — {len(self.completed)}/{len(self.rows)} '+ui('Instalado'))
        self.overall.setValue(sum(bar.value() for _,bar in self.rows.values())//max(1,len(self.rows)))
    def update_progress(self,name,p):
        self.rows[name][1].setValue(p); self.rows[name][0].setText(name+' — '+ui('Baixando / verificando')+f' {p}%'); self.refresh_summary()
    def update_result(self,name,msg):
        if msg=='OK':
            self.completed.add(name); self.rows[name][1].setValue(100)
            self.rows[name][0].setText('✓ '+name+' — '+ui('Instalado'))
        else:
            self.errors[name]=msg; self.rows[name][1].setValue(0)
            self.rows[name][0].setText('! '+name+' — '+ui('Falhou')); self.rows[name][0].setToolTip(msg)
        self.refresh_summary()
    def finished_worker(self):
        self.retry.setEnabled(bool(self.errors)); self.details.setEnabled(bool(self.errors)); self.close_button.setEnabled(True)
    def retry_failed(self):
        if not self.worker.isRunning() and self.errors: self.start_worker(list(self.errors))
    def show_details(self):
        MessageBox(ui('Ver detalhes'), '\n'.join(f'{n}: {e}' for n,e in self.errors.items()), self).exec()
    def reject(self):
        if not self.worker.isRunning(): super().reject()
    def closeEvent(self,event):
        if self.worker.isRunning(): event.ignore()
        else: super().closeEvent(event)


def setup_components(parent=None,update=False):
    names=[n for n in COMPONENTS if not component_present(n) or (update and n in ('yt-dlp','gallery-dl','Deno'))]
    if names: ComponentDialog(names,parent).exec()


class PreferenciasDialog(MessageBoxBase):
    """Diálogo de preferências; só grava as alterações ao confirmar."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_app = parent
        self.cfg_atual = dict(getattr(parent, "config", CONFIG_PADRAO))
        cfg = self.cfg_atual

        self.yesButton.setText(t("pref_salvar", cfg))
        self.cancelButton.setText(t("pref_cancelar", cfg))
        self._idioma_original = obter_idioma(cfg)
        self._codigos_idioma = list(IDIOMAS_DISPONIVEIS)
        self._pasta_original = cfg.get("pasta_downloads", "")
        self._pasta_extra_original = cfg.get("pasta_biblioteca_extra", "")
        self._pasta_selecionada = self._pasta_original
        self._pasta_extra_selecionada = self._pasta_extra_original

        self.titleLabel = SubtitleLabel(t("pref_titulo", cfg), self)
        self.viewLayout.addWidget(self.titleLabel)
        corpo = QHBoxLayout()
        self.categorias = ListWidget(self)
        self.categorias.setFixedWidth(155)
        self.paginas = QStackedWidget(self)
        corpo.addWidget(self.categorias)
        corpo.addWidget(self.paginas, 1)
        self.viewLayout.addLayout(corpo)
        def pagina(nome):
            area = QScrollArea(self)
            area.setWidgetResizable(True)
            area.setFrameShape(QScrollArea.Shape.NoFrame)
            painel = QWidget()
            layout = QVBoxLayout(painel)
            layout.setSpacing(12)
            layout.addWidget(SubtitleLabel(ui(nome), painel))
            area.setWidget(painel)
            self.paginas.addWidget(area)
            self.categorias.addItem(ui(nome))
            return painel, layout
        conteudo, lay = pagina("Aparência")
        lay.addSpacing(4)
        lay.addWidget(BodyLabel(t("idioma_label", cfg), conteudo))
        self.combo_idioma = ComboBox(conteudo)
        self.combo_idioma.addItems([IDIOMAS_DISPONIVEIS[c] for c in self._codigos_idioma])
        self.combo_idioma.setCurrentIndex(self._codigos_idioma.index(self._idioma_original))
        lay.addWidget(self.combo_idioma)
        lay.addSpacing(8)
        lay.addWidget(BodyLabel(ui("Tema:"), conteudo))
        self.combo_tema = ComboBox(conteudo)
        self.combo_tema.addItems([ui("Claro"), ui("Escuro")])
        self.combo_tema.setCurrentIndex(0 if cfg.get("tema") == "light" else 1)
        lay.addWidget(self.combo_tema)
        lay.addStretch(1)
        conteudo, lay = pagina("Biblioteca")
        lay.addSpacing(8)
        lay.addWidget(BodyLabel(t("pref_pasta_principal", cfg), conteudo))
        linha = QHBoxLayout()
        self.lbl_pasta = BodyLabel(resolver_pasta_config(self._pasta_original), conteudo)
        self.lbl_pasta.setFixedHeight(32)
        self.lbl_pasta.setStyleSheet(estilo_tema("background-color: #334155; padding: 5px 10px; border-radius: 4px;"))
        linha.addWidget(self.lbl_pasta, 1)
        self.btn_escolher_pasta = PushButton(t("pref_escolher", cfg), conteudo)
        self.btn_escolher_pasta.clicked.connect(self.escolher_pasta)
        linha.addWidget(self.btn_escolher_pasta)
        lay.addLayout(linha)

        lay.addSpacing(8)
        lay.addWidget(BodyLabel(t("pref_pasta_extra", cfg), conteudo))
        linha_extra = QHBoxLayout()
        texto_extra = resolver_pasta_config(self._pasta_extra_original) if self._pasta_extra_original else t("pref_sem_pasta_extra", cfg)
        self.lbl_pasta_extra = BodyLabel(texto_extra, conteudo)
        self.lbl_pasta_extra.setFixedHeight(32)
        self.lbl_pasta_extra.setStyleSheet(estilo_tema("background-color: #334155; padding: 5px 10px; border-radius: 4px;"))
        linha_extra.addWidget(self.lbl_pasta_extra, 1)
        self.btn_escolher_pasta_extra = PushButton(t("pref_escolher", cfg), conteudo)
        self.btn_escolher_pasta_extra.clicked.connect(self.escolher_pasta_extra)
        linha_extra.addWidget(self.btn_escolher_pasta_extra)
        self.btn_remover_pasta_extra = PushButton(t("pref_remover", cfg), conteudo)
        self.btn_remover_pasta_extra.clicked.connect(self.remover_pasta_extra)
        self.btn_remover_pasta_extra.setEnabled(bool(self._pasta_extra_original))
        linha_extra.addWidget(self.btn_remover_pasta_extra)
        lay.addLayout(linha_extra)
        lay.addWidget(CaptionLabel(t("pref_dica_extra", cfg), conteudo))

        lay.addSpacing(8)
        lay.addStretch(1)
        conteudo, lay = pagina("Downloads")
        lay.addWidget(BodyLabel(t("pref_qualidade", cfg), conteudo))
        self.combo_qualidade = ComboBox(conteudo)
        self.combo_qualidade.addItems(["Melhor", "1080p", "720p", "480p", "MP3"])
        qualidade = cfg.get("qualidade", "Melhor")
        self.combo_qualidade.setCurrentText(qualidade if qualidade in ["Melhor", "1080p", "720p", "480p", "MP3"] else "Melhor")
        lay.addWidget(self.combo_qualidade)

        lay.addSpacing(8)
        lay.addStretch(1)
        conteudo, lay = pagina("Geral")
        lay.addWidget(BodyLabel(t("pref_opcoes", cfg), conteudo))
        self.chk_clipboard = CheckBox(t("pref_clipboard", cfg), conteudo)
        self.chk_clipboard.setChecked(bool(getattr(parent, "monitorar_clipboard", cfg.get("monitorar_clipboard", True))))
        lay.addWidget(self.chk_clipboard)
        self.chk_ocultos = CheckBox(t("pref_ocultos", cfg), conteudo)
        self.chk_ocultos.setChecked(bool(getattr(parent, "mostrar_ocultos_global", cfg.get("mostrar_ocultos_global", False))))
        lay.addWidget(self.chk_ocultos)
        self.chk_meta_concluidos = CheckBox(t("pref_meta_concluidos", cfg), conteudo)
        self.chk_meta_concluidos.setChecked(bool(cfg.get("manter_metadados_concluidos", True)))
        lay.addWidget(self.chk_meta_concluidos)
        self.chk_preview_hover = CheckBox(t("pref_preview_hover", cfg), conteudo)
        self.chk_preview_hover.setChecked(bool(cfg.get("preview_hover_video", True)))
        lay.addWidget(self.chk_preview_hover)

        lay.addSpacing(10)
        self.btn_logs = PushButton(FluentIcon.COMMAND_PROMPT, t("pref_ver_logs", cfg), conteudo)
        self.btn_logs.clicked.connect(self.abrir_logs)
        lay.addWidget(self.btn_logs)
        lay.addStretch(1)
        conteudo, lay = pagina("Componentes")
        for name in COMPONENTS:
            lay.addWidget(BodyLabel(name + (" ✓" if component_present(name) else " —"), conteudo))
        # Runtime updates are restricted to missing components at startup; tools
        # can be updated on next launch to avoid replacing active executables.
        btn = PushButton(ui("Atualizar ferramentas"), conteudo)
        btn.clicked.connect(self.agendar_componentes)
        lay.addWidget(btn)
        lay.addStretch(1)
        conteudo, lay = pagina("Sobre")
        lay.addWidget(BodyLabel("Copyright © 2026 Giggio Guido — GPL-3.0-only", conteudo))
        lay.addWidget(TitleLabel(f"Guido Downloader v{VERSAO}", conteudo))
        lay.addWidget(BodyLabel(ui("Seu gerenciador de mídia portable."), conteudo))
        info = BodyLabel(f"PORTABLE\n{pasta_aplicativo()}\nPython + PyQt6 + Fluent-Widgets\nyt-dlp + gallery-dl\nSQLite", conteudo)
        info.setWordWrap(True)
        lay.addWidget(info)
        lay.addWidget(SubtitleLabel("Changelog", conteudo))
        changelog = TextEdit(conteudo)
        changelog.setReadOnly(True)
        try:
            with open(os.path.join(pasta_aplicativo(), "changelog.txt"), encoding="utf-8") as f:
                changelog.setPlainText(f.read())
        except OSError:
            changelog.setPlainText(ui("Não foi possível carregar o changelog."))
        lay.addWidget(changelog, 1)
        self.categorias.currentRowChanged.connect(self.paginas.setCurrentIndex)
        self.categorias.setCurrentRow(0)
        self.paginas.setMinimumHeight(320)
        self.widget.setMinimumWidth(min(820, max(580, parent.width()-40)))

    def agendar_componentes(self):
        path=Path(pasta_aplicativo())/'Data'/'update-tools.flag'
        path.touch()
        MessageBox(ui("Componentes"), {"pt":"Atualização agendada para a próxima abertura.","en":"Update scheduled for next launch.","es":"Actualización programada para el próximo inicio."}[_UI_LANGUAGE], self.parent_app).exec()

    def escolher_pasta(self):
        inicial = resolver_pasta_config(self._pasta_selecionada)
        pasta = QFileDialog.getExistingDirectory(self, "Selecionar Pasta Principal", inicial)
        if pasta:
            self._pasta_selecionada = os.path.normpath(pasta)
            self.lbl_pasta.setText(self._pasta_selecionada)

    def escolher_pasta_extra(self):
        inicial = resolver_pasta_config(self._pasta_extra_selecionada) if self._pasta_extra_selecionada else resolver_pasta_config(self._pasta_selecionada)
        pasta = QFileDialog.getExistingDirectory(self, "Selecionar Pasta Adicional da Biblioteca", inicial)
        if pasta:
            self._pasta_extra_selecionada = os.path.normpath(pasta)
            self.lbl_pasta_extra.setText(self._pasta_extra_selecionada)
            self.btn_remover_pasta_extra.setEnabled(True)

    def remover_pasta_extra(self):
        self._pasta_extra_selecionada = ""
        self.lbl_pasta_extra.setText(t("pref_sem_pasta_extra", self.cfg_atual))
        self.btn_remover_pasta_extra.setEnabled(False)

    def abrir_logs(self):
        if self.parent_app is not None:
            LogsDialog(self.parent_app).exec()

    def salvar(self):
        """Valida, persiste e aplica as preferências selecionadas."""
        if self.parent_app is None:
            return False
        app = self.parent_app
        nova = dict(app.config)
        nova.update({
            "idioma": self._codigos_idioma[self.combo_idioma.currentIndex()],
            "tema": "light" if self.combo_tema.currentIndex() == 0 else "dark",
            "idioma_definido": True,
            "pasta_downloads": self._pasta_selecionada,
            "pasta_biblioteca_extra": self._pasta_extra_selecionada,
            "qualidade": self.combo_qualidade.currentText(),
            "monitorar_clipboard": self.chk_clipboard.isChecked(),
            "mostrar_ocultos_global": self.chk_ocultos.isChecked(),
            "manter_metadados_concluidos": self.chk_meta_concluidos.isChecked(),
            "preview_hover_video": self.chk_preview_hover.isChecked(),
        })
        # Evita configurar uma segunda raiz redundante ou aninhada na principal.
        if nova["pasta_biblioteca_extra"]:
            principal = os.path.normcase(os.path.abspath(resolver_pasta_config(nova["pasta_downloads"])))
            extra = os.path.normcase(os.path.abspath(resolver_pasta_config(nova["pasta_biblioteca_extra"])))
            if extra == principal or extra.startswith(principal + os.sep) or principal.startswith(extra + os.sep):
                InfoBar.warning(title="Pasta adicional inválida", content="Escolha uma pasta diferente e que não esteja dentro da pasta principal (ou vice-versa).", parent=self, duration=3500)
                return False
        atualizar_biblioteca = any(nova.get(k) != app.config.get(k) for k in ("pasta_downloads", "pasta_biblioteca_extra", "mostrar_ocultos_global"))
        mudou_aparencia = any(nova.get(k) != app.config.get(k) for k in ("idioma", "tema"))
        if not salvar_config(nova):
            raise OSError("Não foi possível gravar as preferências / Could not save preferences")
        app.config = nova
        app.mostrar_ocultos_global = nova["mostrar_ocultos_global"]
        app.monitorar_clipboard = nova["monitorar_clipboard"]
        app._iniciar_monitor_clipboard()
        if mudou_aparencia:
            app.atualizar_aparencia()
        try:
            if atualizar_biblioteca:
                app.biblioteca_interface.pasta_atual = app.biblioteca_interface._pasta_raiz()
                app.biblioteca_interface._carregar_pasta(app.biblioteca_interface.pasta_atual)
        except Exception as erro:
            app.logger.warning("Não foi possível atualizar a biblioteca após alterar as preferências: %s", erro)
        InfoBar.success(title=t("pref_salvo_titulo", app.config), content=t("pref_salvo_msg", app.config), parent=app, position=InfoBarPosition.BOTTOM, duration=2500)
        return True

class AdicionarTorrentDialog(MessageBoxBase):
    """Modal de confirmação ao adicionar um arquivo .torrent (seleção de arquivos, pasta e início)."""
    def __init__(self, caminho_torrent: str, pasta_inicial: str, parent_app=None, parent=None):
        super().__init__(parent)
        self.caminho_torrent = caminho_torrent
        self.parent_app = parent_app
        self.pasta_destino = pasta_inicial
        if not os.path.isabs(self.pasta_destino):
            self.pasta_destino = os.path.join(pasta_aplicativo(), self.pasta_destino)

        info = _parsear_arquivos_torrent(caminho_torrent)
        self.nome_torrent = info["nome"]
        self.arquivos_info = info["arquivos"]

        self.titleLabel = SubtitleLabel(ui('Adicionar Torrent'), self)
        self.viewLayout.addWidget(self.titleLabel)

        # Cabeçalho do torrent
        lbl_nome = StrongBodyLabel(self.nome_torrent, self)
        self.viewLayout.addWidget(lbl_nome)

        livre_txt = ""
        try:
            uso = shutil.disk_usage(self.pasta_destino if os.path.exists(self.pasta_destino) else pasta_aplicativo())
            livre_txt = f"  ({formatar_bytes(uso.free)} disponíveis no disco)"
        except Exception:
            pass

        self.lbl_resumo = CaptionLabel(
            f"{len(self.arquivos_info)} arquivo(s), {formatar_bytes(info['tamanho_total'])}{livre_txt}",
            self
        )
        self.lbl_resumo.setStyleSheet(f"color: {TEXT_MUTED};")
        self.viewLayout.addWidget(self.lbl_resumo)

        # Tabela de arquivos com checkbox
        self.tabela_arquivos = TableWidget(self)
        self.tabela_arquivos.setColumnCount(2)
        self.tabela_arquivos.setHorizontalHeaderLabels([ui('Nome'), ui('Tamanho')])
        self.tabela_arquivos.verticalHeader().setVisible(False)
        self.tabela_arquivos.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela_arquivos.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.tabela_arquivos.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabela_arquivos.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tabela_arquivos.setMinimumHeight(210)
        self.tabela_arquivos.setMaximumHeight(260)

        self._checkboxes_arquivos = []
        self.tabela_arquivos.setRowCount(len(self.arquivos_info))
        for idx, arq in enumerate(self.arquivos_info):
            chk = CheckBox(arq["nome"], self.tabela_arquivos)
            chk.setChecked(arq["selecionado"])
            chk.stateChanged.connect(self._recalcular_selecao)
            self._checkboxes_arquivos.append(chk)
            self.tabela_arquivos.setCellWidget(idx, 0, chk)

            item_tam = QTableWidgetItem(formatar_bytes(arq["tamanho"]))
            item_tam.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.tabela_arquivos.setItem(idx, 1, item_tam)

        self.viewLayout.addWidget(self.tabela_arquivos)

        # Pasta de destino
        self.viewLayout.addWidget(BodyLabel("Baixar este torrent para:", self))
        linha_pasta = QHBoxLayout()
        self.entry_pasta = LineEdit(self)
        self.entry_pasta.setText(self.pasta_destino)
        self.entry_pasta.setReadOnly(True)
        self.entry_pasta.setFixedHeight(34)
        linha_pasta.addWidget(self.entry_pasta, stretch=1)

        self.btn_change = PushButton(ui('Alterar'), self)
        self.btn_change.setFixedHeight(34)
        self.btn_change.clicked.connect(self._escolher_pasta)
        linha_pasta.addWidget(self.btn_change)
        self.viewLayout.addLayout(linha_pasta)

        # Opções inferiores
        self.chk_iniciar_agora = CheckBox("Iniciar download quando o torrent for adicionado", self)
        self.chk_iniciar_agora.setChecked(True)
        self.viewLayout.addWidget(self.chk_iniciar_agora)

        self.chk_nao_mostrar = CheckBox("Não mostrar esta janela na próxima vez que adicionar um torrent", self)
        self.chk_nao_mostrar.setChecked(False)
        self.viewLayout.addWidget(self.chk_nao_mostrar)

        self.yesButton.setText(ui('Adicionar'))
        self.cancelButton.setText(ui('Cancelar'))
        self.widget.setMinimumWidth(560)

    def _escolher_pasta(self):
        pasta = QFileDialog.getExistingDirectory(self, "Selecionar pasta de destino", self.entry_pasta.text())
        if pasta:
            self.pasta_destino = pasta
            self.entry_pasta.setText(pasta)

    def _recalcular_selecao(self):
        selecionados = [
            arq for arq, chk in zip(self.arquivos_info, self._checkboxes_arquivos)
            if chk.isChecked()
        ]
        total_bytes = sum(a["tamanho"] for a in selecionados)
        self.yesButton.setEnabled(len(selecionados) > 0)
        self.lbl_resumo.setText(
            f"{len(selecionados)} de {len(self.arquivos_info)} arquivo(s) selecionado(s), {formatar_bytes(total_bytes)}"
        )

    def obter_configuracao(self) -> dict:
        if self.chk_nao_mostrar.isChecked() and self.parent_app and hasattr(self.parent_app, "config"):
            self.parent_app.config["pular_dialogo_torrent"] = True
            salvar_config(self.parent_app.config)

        arquivos_marcados = [
            arq["nome"] for arq, chk in zip(self.arquivos_info, self._checkboxes_arquivos)
            if chk.isChecked()
        ]
        return {
            "nome": self.nome_torrent,
            "pasta_destino": self.pasta_destino,
            "iniciar_agora": self.chk_iniciar_agora.isChecked(),
            "arquivos_selecionados": arquivos_marcados,
        }

class AdicionarDownloadDialog(MessageBoxBase):
    """Modal 'Adicionar download' para links, magnets e arquivos .torrent."""

    MAX_SUGESTOES = 8

    def __init__(self, url, pasta_inicial, parent_app=None, parent=None):
        super().__init__(parent)
        self.parent_app = parent_app
        self._pasta_inicial = pasta_inicial
        self._tags_existentes = self._carregar_tags_existentes()

        # Cabeçalho: título + botão "X" (fechar)
        cabecalho = QHBoxLayout()
        self.titleLabel = SubtitleLabel(ui('Adicionar download'), self)
        cabecalho.addWidget(self.titleLabel)
        cabecalho.addStretch()
        self.btn_fechar = TransparentToolButton(FluentIcon.CLOSE, self)
        self.btn_fechar.setFixedSize(32, 32)
        self.btn_fechar.setToolTip(ui('Fechar'))
        self.btn_fechar.clicked.connect(self.reject)
        cabecalho.addWidget(self.btn_fechar)
        self.viewLayout.addLayout(cabecalho)

        # Link / magnet / caminho do .torrent (já vem preenchido)
        self.viewLayout.addSpacing(6)
        self.viewLayout.addWidget(BodyLabel(ui('Link, magnet ou arquivo .torrent:'), self))
        linha_url = QHBoxLayout()
        self.entry_url = LineEdit(self)
        self.entry_url.setText(url)
        self.entry_url.setCursorPosition(0)
        self.entry_url.setClearButtonEnabled(True)
        self.entry_url.setFixedHeight(34)
        self.entry_url.textChanged.connect(self._validar)
        linha_url.addWidget(self.entry_url, stretch=1)
        self.btn_colar = ToolButton(FluentIcon.PASTE, self)
        self.btn_colar.setFixedSize(34, 34)
        self.btn_colar.setToolTip(ui('Colar da área de transferência'))
        self.btn_colar.clicked.connect(self._colar_da_area_de_transferencia)
        linha_url.addWidget(self.btn_colar)
        self.viewLayout.addLayout(linha_url)

        # Usar TAGs + campo de texto
        self.viewLayout.addSpacing(6)
        linha_tags = QHBoxLayout()
        self.chk_tags = CheckBox(ui('Usar TAGs'), self)
        self.chk_tags.stateChanged.connect(self._ao_alternar_tags)
        linha_tags.addWidget(self.chk_tags)
        self.entry_tags = LineEdit(self)
        self.entry_tags.setPlaceholderText("Digite as TAGs separadas por vírgula (ex.: praia, verão)")
        self.entry_tags.setFixedHeight(34)
        self.entry_tags.setEnabled(False)
        self.entry_tags.textChanged.connect(self._atualizar_sugestoes)
        linha_tags.addWidget(self.entry_tags, stretch=1)
        self.viewLayout.addLayout(linha_tags)

        # Sugestões de TAGs já existentes (aparecem conforme o usuário digita)
        self.lbl_info_tags = CaptionLabel("", self)
        self.lbl_info_tags.setStyleSheet(f"color: {FLUENT_TEXTO_SUAVE}; background: transparent;")
        self.viewLayout.addWidget(self.lbl_info_tags)
        self.container_sugestoes = QWidget(self)
        self.container_sugestoes.setStyleSheet(estilo_tema("background: transparent;"))
        self.container_sugestoes.setMinimumHeight(30)
        self.flow_sugestoes = FlowLayout(self.container_sugestoes, needAni=False)
        self.flow_sugestoes.setContentsMargins(0, 0, 0, 0)
        self.flow_sugestoes.setHorizontalSpacing(6)
        self.flow_sugestoes.setVerticalSpacing(6)
        self.viewLayout.addWidget(self.container_sugestoes)

        # Pasta de destino (padrão: pasta raiz principal das Preferências)
        self.viewLayout.addSpacing(6)
        self.viewLayout.addWidget(BodyLabel(ui('Salvar em:'), self))
        linha_pasta = QHBoxLayout()
        self.entry_pasta = LineEdit(self)
        self.entry_pasta.setText(pasta_inicial)
        self.entry_pasta.setFixedHeight(34)
        self.entry_pasta.textChanged.connect(self._validar)
        linha_pasta.addWidget(self.entry_pasta, stretch=1)
        self.btn_pasta = ToolButton(FluentIcon.FOLDER, self)
        self.btn_pasta.setFixedSize(34, 34)
        self.btn_pasta.setToolTip(ui('Escolher pasta'))
        self.btn_pasta.clicked.connect(self._escolher_pasta)
        linha_pasta.addWidget(self.btn_pasta)
        self.viewLayout.addLayout(linha_pasta)

        # Botões
        self.yesButton.setText(ui('Download'))
        self.cancelButton.setText(ui('Cancelar'))
        self.widget.setMinimumWidth(600)

        self._validar()

    # --- Dados -----------------------------------------------------------------
    def _carregar_tags_existentes(self):
        """Todas as TAGs já usadas na biblioteca, da mais usada para a menos usada."""
        contagem = {}
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT tags FROM midias WHERE tags IS NOT NULL AND tags != ''")
            linhas = cursor.fetchall()
            conn.close()
            for (tags_str,) in linhas:
                for bruta in (tags_str or "").split(","):
                    tag = bruta.strip()
                    if not tag:
                        continue
                    chave = tag.lower()
                    if chave not in contagem:
                        contagem[chave] = {"nome": tag, "qtd": 0}
                    contagem[chave]["qtd"] += 1
        except Exception as e:
            print(f"[AdicionarDownload] erro ao ler tags: {e}")
        ordenadas = sorted(contagem.values(), key=lambda i: (-i["qtd"], i["nome"].lower()))
        return [i["nome"] for i in ordenadas]

    def _dividir_tags(self):
        """Separa o texto do campo em (tags já digitadas, texto da tag que está sendo digitada)."""
        partes = self.entry_tags.text().split(",")
        token = partes[-1].strip()
        anteriores = [p.strip() for p in partes[:-1] if p.strip()]
        return anteriores, token

    @staticmethod
    def _normalizar_tags(texto):
        """Remove vazias e repetidas (sem diferenciar maiúsculas) e junta com ', '."""
        vistas = set()
        resultado = []
        for bruta in (texto or "").split(","):
            tag = bruta.strip()
            if tag and tag.lower() not in vistas:
                vistas.add(tag.lower())
                resultado.append(tag)
        return ", ".join(resultado)

    # --- Interação -------------------------------------------------------------
    def _colar_da_area_de_transferencia(self):
        texto = QApplication.clipboard().text().strip()
        if texto:
            self.entry_url.setText(texto)
            self.entry_url.setCursorPosition(0)

    def _escolher_pasta(self):
        atual = self.entry_pasta.text().strip()
        if not atual or not os.path.isdir(atual):
            atual = self._pasta_inicial
        pasta = QFileDialog.getExistingDirectory(self, "Selecionar pasta de destino", atual)
        if pasta:
            self.entry_pasta.setText(os.path.normpath(pasta))

    def _validar(self):
        ok = bool(self.entry_url.text().strip()) and bool(self.entry_pasta.text().strip())
        self.yesButton.setEnabled(ok)

    def _ao_alternar_tags(self):
        usar = self.chk_tags.isChecked()
        self.entry_tags.setEnabled(usar)
        self._atualizar_sugestoes()
        if usar:
            self.entry_tags.setFocus()

    def _limpar_sugestoes(self):
        while self.flow_sugestoes.count():
            item = self.flow_sugestoes.takeAt(0)
            if item is None:
                continue
            w = item.widget() if hasattr(item, "widget") else item
            if isinstance(w, QWidget):
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def _atualizar_sugestoes(self):
        """Mostra TAGs existentes que combinam com o que o usuário está digitando."""
        self._limpar_sugestoes()
        if not self.chk_tags.isChecked():
            self.lbl_info_tags.setText("")
            return

        anteriores, token = self._dividir_tags()
        usadas = {t.lower() for t in anteriores}
        candidatas = [t for t in self._tags_existentes if t.lower() not in usadas]

        if token:
            t_low = token.lower()
            candidatas = [t for t in candidatas if t_low in t.lower()]
            candidatas.sort(key=lambda t: not t.lower().startswith(t_low))  # começa com o texto digitado primeiro
            if len(candidatas) == 1 and candidatas[0].lower() == t_low:
                candidatas = []  # já digitou a tag existente por inteiro

        candidatas = candidatas[:self.MAX_SUGESTOES]

        if candidatas:
            self.lbl_info_tags.setText("Sugestões:" if token else "TAGs mais usadas:")
        elif token and token.lower() not in {t.lower() for t in self._tags_existentes}:
            self.lbl_info_tags.setText(f"Nova TAG \"{token}\": será criada normalmente.")
        else:
            self.lbl_info_tags.setText("")

        for tag in candidatas:
            chip = PushButton(tag, self.container_sugestoes)
            chip.setFixedHeight(26)
            chip.clicked.connect(lambda checked=False, t=tag: self._inserir_tag(t))
            self.flow_sugestoes.addWidget(chip)

    def _inserir_tag(self, tag):
        """Troca o texto que está sendo digitado pela TAG escolhida e já prepara a próxima."""
        anteriores, _ = self._dividir_tags()
        self.entry_tags.setText(", ".join(anteriores + [tag]) + ", ")
        self.entry_tags.setFocus()
        self.entry_tags.setCursorPosition(len(self.entry_tags.text()))

    # --- Resultado -------------------------------------------------------------
    def obter_configuracao(self) -> dict:
        tags = self._normalizar_tags(self.entry_tags.text()) if self.chk_tags.isChecked() else ""
        return {
            "url": self.entry_url.text().strip(),
            "pasta_destino": self.entry_pasta.text().strip(),
            "tags": tags,
        }

# ==============================================================================
# 8. TELAS PRINCIPAIS DA INTERFACE
# ==============================================================================

# ------------------------------------------------------------------------------
# 8.1 TELA: DASHBOARD
# ------------------------------------------------------------------------------
class DashboardInterface(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_app = parent
        self.setObjectName("dashboardInterface")
        self.setStyleSheet(estilo_tema("QWidget#dashboardInterface { background: transparent; }"))
        
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(estilo_tema("QScrollArea { border: none; background: transparent; }"))
        
        container = QWidget()
        container.setStyleSheet(estilo_tema("background: transparent;"))
        self.layout_principal = QVBoxLayout(container)
        self.layout_principal.setSpacing(15)
        self.layout_principal.setContentsMargins(30, 25, 30, 30)
        
        scroll.setWidget(container)
        
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        
        self.title = TitleLabel("Dashboard", self)
        self.layout_principal.addWidget(self.title)
        
        self.subtitle = SubtitleLabel(ui('Visão geral da sua biblioteca e do seu disco.'), self)
        self.layout_principal.addWidget(self.subtitle)
        
        # Cards de contagem
        linha_cards = QHBoxLayout()
        linha_cards.setSpacing(15)
        self.card_total = self._criar_card_estatistica(FluentIcon.LIBRARY, "0", "Mídias na biblioteca", "#2563eb")
        self.card_videos = self._criar_card_estatistica(FluentIcon.MOVIE, "0", "Vídeos", "#10b981")
        self.card_fotos = self._criar_card_estatistica(FluentIcon.PHOTO, "0", "Fotos", "#f59e0b")
        self.card_audio = self._criar_card_estatistica(FluentIcon.MUSIC, "0", "Áudios", "#8b5cf6")
        
        for c in (self.card_total, self.card_videos, self.card_fotos, self.card_audio):
            linha_cards.addWidget(c)
        self.layout_principal.addLayout(linha_cards)
        
        # Cards de sugestão (vídeo + imagem)
        linha_sugestoes = QHBoxLayout()
        linha_sugestoes.setSpacing(15)
        
        # Card de sugestão de vídeo
        self.card_sugestao_video = CardWidget(self)
        sugestao_video_layout = QVBoxLayout(self.card_sugestao_video)
        sugestao_video_layout.setContentsMargins(20, 15, 20, 15)
        sugestao_video_layout.setSpacing(10)
        
        cab_video = QHBoxLayout()
        ic_video = IconWidget(FluentIcon.MOVIE, self)
        ic_video.setFixedSize(24, 24)
        cab_video.addWidget(ic_video)
        cab_video.addWidget(BodyLabel(ui('Sugestão de vídeo'), self))
        cab_video.addStretch()
        sugestao_video_layout.addLayout(cab_video)
        
        self.preview_video = VideoHoverPreview("", self)
        self.preview_video.setVisible(False)
        sugestao_video_layout.addWidget(self.preview_video, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self.lbl_sugestao_video_nome = BodyLabel(ui('Nenhum vídeo na biblioteca'), self)
        self.lbl_sugestao_video_nome.setWordWrap(True)
        self.lbl_sugestao_video_nome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sugestao_video_layout.addWidget(self.lbl_sugestao_video_nome)
        
        btn_video_outra = PushButton(ui('🎲 Outra sugestão'), self)
        btn_video_outra.clicked.connect(lambda: self._sortear_sugestao("video"))
        sugestao_video_layout.addWidget(btn_video_outra)
        
        self.card_sugestao_video.mousePressEvent = lambda e: self._abrir_sugestao_atual("video")
        self.card_sugestao_video.setCursor(Qt.CursorShape.PointingHandCursor)
        
        linha_sugestoes.addWidget(self.card_sugestao_video)
        
        # Card de sugestão de imagem
        self.card_sugestao_imagem = CardWidget(self)
        sugestao_imagem_layout = QVBoxLayout(self.card_sugestao_imagem)
        sugestao_imagem_layout.setContentsMargins(20, 15, 20, 15)
        sugestao_imagem_layout.setSpacing(10)
        
        cab_imagem = QHBoxLayout()
        ic_imagem = IconWidget(FluentIcon.PHOTO, self)
        ic_imagem.setFixedSize(24, 24)
        cab_imagem.addWidget(ic_imagem)
        cab_imagem.addWidget(BodyLabel(ui('Sugestão de imagem'), self))
        cab_imagem.addStretch()
        sugestao_imagem_layout.addLayout(cab_imagem)
        
        self.lbl_sugestao_imagem = QLabel(self)
        self.lbl_sugestao_imagem.setFixedSize(280, 158)
        self.lbl_sugestao_imagem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_sugestao_imagem.setStyleSheet(estilo_tema("background-color: #334155; border-radius: 6px; color: #94a3b8; font-size: 32px;"))
        self.lbl_sugestao_imagem.setText("📸")
        sugestao_imagem_layout.addWidget(self.lbl_sugestao_imagem, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self.lbl_sugestao_imagem_nome = BodyLabel(ui('Nenhuma imagem na biblioteca'), self)
        self.lbl_sugestao_imagem_nome.setWordWrap(True)
        self.lbl_sugestao_imagem_nome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sugestao_imagem_layout.addWidget(self.lbl_sugestao_imagem_nome)
        
        btn_imagem_outra = PushButton(ui('🎲 Outra sugestão'), self)
        btn_imagem_outra.clicked.connect(lambda: self._sortear_sugestao("foto"))
        sugestao_imagem_layout.addWidget(btn_imagem_outra)
        
        self.card_sugestao_imagem.mousePressEvent = lambda e: self._abrir_sugestao_atual("foto")
        self.card_sugestao_imagem.setCursor(Qt.CursorShape.PointingHandCursor)
        
        linha_sugestoes.addWidget(self.card_sugestao_imagem)
        
        self.layout_principal.addLayout(linha_sugestoes)
        
        # Uso do disco
        self.card_disco = CardWidget(self)
        disco_layout = QVBoxLayout(self.card_disco)
        disco_layout.setContentsMargins(20, 15, 20, 15)
        disco_layout.setSpacing(8)
        
        cabecalho_disco = QHBoxLayout()
        icone_disco = IconWidget(FluentIcon.PIE_SINGLE, self)
        icone_disco.setFixedSize(24, 24)
        cabecalho_disco.addWidget(icone_disco)
        cabecalho_disco.addWidget(BodyLabel(ui('Uso do disco (pasta de downloads)'), self))
        cabecalho_disco.addStretch()
        self.lbl_disco_texto = CaptionLabel(ui('Calculando...'), self)
        cabecalho_disco.addWidget(self.lbl_disco_texto)
        disco_layout.addLayout(cabecalho_disco)
        
        self.barra_disco = ProgressBar(self)
        self.barra_disco.setValue(0)
        disco_layout.addWidget(self.barra_disco)
        
        self.lbl_disco_livre = CaptionLabel("", self)
        disco_layout.addWidget(self.lbl_disco_livre)
        
        self.layout_principal.addWidget(self.card_disco)
        
        # Atalhos rápidos
        card_atalhos = CardWidget(self)
        atalhos_layout = QVBoxLayout(card_atalhos)
        atalhos_layout.setContentsMargins(20, 15, 20, 15)
        atalhos_layout.setSpacing(10)
        
        atalhos_layout.addWidget(BodyLabel(ui('Atalhos rápidos'), self))
        
        linha_botoes = QHBoxLayout()
        linha_botoes.setSpacing(10)
        btn_downloads = PushButton(FluentIcon.DOWNLOAD, ui('Ir para Downloads'), self)
        btn_downloads.clicked.connect(self._ir_para_downloads)
        btn_abrir_pasta = PushButton(FluentIcon.FOLDER, ui('Abrir Pasta de Downloads'), self)
        btn_abrir_pasta.clicked.connect(self._abrir_pasta_downloads)
        btn_atualizar = PushButton(FluentIcon.UPDATE, ui('Atualizar Estatísticas'), self)
        btn_atualizar.clicked.connect(self._atualizar_estatisticas)
        btn_logs = PushButton(FluentIcon.COMMAND_PROMPT, ui('Ver Logs'), self)
        btn_logs.clicked.connect(self._abrir_logs)
        
        for b in (btn_downloads, btn_abrir_pasta, btn_atualizar, btn_logs):
            linha_botoes.addWidget(b)
        linha_botoes.addStretch()
        atalhos_layout.addLayout(linha_botoes)
        
        self.layout_principal.addWidget(card_atalhos)
        
        # Últimos downloads
        self.card_ultimos = CardWidget(self)
        ultimos_layout = QVBoxLayout(self.card_ultimos)
        ultimos_layout.setContentsMargins(20, 15, 20, 15)
        ultimos_layout.setSpacing(8)
        
        cab = QHBoxLayout()
        ic = IconWidget(FluentIcon.HISTORY, self)
        ic.setFixedSize(24, 24)
        cab.addWidget(ic)
        cab.addWidget(BodyLabel(ui('Últimos downloads'), self))
        cab.addStretch()
        ultimos_layout.addLayout(cab)
        
        self.lbl_ultimos = BodyLabel(ui('Nenhum download ainda.'), self)
        ultimos_layout.addWidget(self.lbl_ultimos)
        
        self.layout_principal.addWidget(self.card_ultimos)
        
        self.layout_principal.addStretch()
        
        # Estado das sugestões
        self._sugestao_video_atual = None
        self._sugestao_imagem_atual = None
        
        QTimer.singleShot(200, self._atualizar_estatisticas)
    
    def _criar_card_estatistica(self, icone, valor, titulo, cor):
        card = CardWidget(self)
        card.setFixedHeight(110)
        card.setMinimumWidth(150)
        
        lay = QHBoxLayout(card)
        lay.setContentsMargins(18, 12, 18, 12)
        lay.setSpacing(14)
        
        ic = IconWidget(icone, card)
        ic.setFixedSize(40, 40)
        ic.setStyleSheet(f"color: {cor};")
        lay.addWidget(ic)
        
        txt = QVBoxLayout()
        txt.setSpacing(2)
        lbl_valor = StrongBodyLabel(valor, card)
        fonte_valor = QFont(lbl_valor.font())
        fonte_valor.setPointSize(20)
        fonte_valor.setBold(True)
        lbl_valor.setFont(fonte_valor)
        txt.addWidget(lbl_valor)
        
        lbl_titulo = CaptionLabel(titulo, card)
        txt.addWidget(lbl_titulo)
        
        lay.addLayout(txt)
        lay.addStretch()
        
        card.lbl_valor = lbl_valor
        return card
    
    def _atualizar_estatisticas(self):
        """Atualiza estatísticas do dashboard SEM re-varrer a biblioteca."""
        try:
            # NÃO chama _sincronizar_pasta aqui — já foi feito no splash
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT tipo, COUNT(*), COALESCE(SUM(tamanho),0) "
                "FROM midias WHERE oculto = 0 GROUP BY tipo"
            )
            linhas = cursor.fetchall()
            conn.close()
            
            contagem = {"video": 0, "foto": 0, "audio": 0}
            total_bytes = 0
            for tipo, qtd, soma in linhas:
                if tipo in contagem:
                    contagem[tipo] = qtd
                    total_bytes += soma
            
            total_midias = sum(contagem.values())
            self.card_total.lbl_valor.setText(str(total_midias))
            self.card_videos.lbl_valor.setText(str(contagem["video"]))
            self.card_fotos.lbl_valor.setText(str(contagem["foto"]))
            self.card_audio.lbl_valor.setText(str(contagem["audio"]))
            
            # Uso do disco
            pasta = resolver_pasta_config(self.parent_app.config.get("pasta_downloads", ""))
            try:
                uso = shutil.disk_usage(pasta)
                percent = int((uso.used / uso.total) * 100) if uso.total else 0
                self.barra_disco.setValue(percent)
                self.lbl_disco_texto.setText(f"{formatar_bytes(total_bytes)} usados na biblioteca")
                self.lbl_disco_livre.setText(
                    f"Disco: {formatar_bytes(uso.free)} livres de "
                    f"{formatar_bytes(uso.total)} ({percent}% usado)"
                )
            except Exception:
                self.lbl_disco_texto.setText(ui('Pasta não encontrada'))
            
            # Últimos downloads
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT nome, tipo FROM midias ORDER BY id DESC LIMIT 5")
            ultimos = cursor.fetchall()
            conn.close()
            
            if ultimos:
                texto = "\n".join(
                    f"{'🎬' if t == 'video' else '📸' if t == 'foto' else '🎵'}  {n[:60]}"
                    for n, t in ultimos
                )
                self.lbl_ultimos.setText(texto)
            else:
                self.lbl_ultimos.setText(ui('Nenhum download ainda.'))
            
            # Sorteia sugestões
            self._sortear_sugestao("video")
            self._sortear_sugestao("foto")
            
        except Exception as e:
            print(f"Erro no dashboard: {e}")
    
    def _sortear_sugestao(self, tipo):
        """Sorteia um item aleatório do banco (vídeo ou foto)."""
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT caminho, nome FROM midias WHERE tipo = ? AND oculto = 0 ORDER BY RANDOM() LIMIT 1",
                (tipo,)
            )
            row = cursor.fetchone()
            conn.close()
            
            if row:
                caminho, nome = row
                if tipo == "video":
                    self._sugestao_video_atual = caminho
                    self.preview_video.caminho_video = caminho
                    self.preview_video._carregar_thumbnail()
                    self.preview_video.setVisible(True)
                    self.lbl_sugestao_video_nome.setText(nome or os.path.basename(caminho))
                else:
                    self._sugestao_imagem_atual = caminho
                    self.lbl_sugestao_imagem_nome.setText(nome or os.path.basename(caminho))
                    # Carrega imagem
                    try:
                        pixmap = QPixmap(caminho)
                        if not pixmap.isNull():
                            scaled = pixmap.scaled(
                                280, 158, Qt.AspectRatioMode.KeepAspectRatio,
                                Qt.TransformationMode.SmoothTransformation
                            )
                            self.lbl_sugestao_imagem.setPixmap(scaled)
                    except Exception:
                        self.lbl_sugestao_imagem.setText("📸")
            else:
                if tipo == "video":
                    self._sugestao_video_atual = None
                    self.preview_video.setVisible(False)
                    self.lbl_sugestao_video_nome.setText(ui('Nenhum vídeo na biblioteca'))
                else:
                    self._sugestao_imagem_atual = None
                    self.lbl_sugestao_imagem.setText("📸")
                    self.lbl_sugestao_imagem_nome.setText(ui('Nenhuma imagem na biblioteca'))
        except Exception as e:
            print(f"Erro ao sortear sugestão: {e}")
    
    def _abrir_sugestao_atual(self, tipo):
        """Abre a sugestão atual no visualizador interno."""
        caminho = self._sugestao_video_atual if tipo == "video" else self._sugestao_imagem_atual
        if caminho and os.path.exists(caminho):
            tipo_midia = "foto" if tipo == "foto" else "video"
            pasta_origem = os.path.dirname(caminho)
            
            # Abre no visualizador interno
            viewer = getattr(self.parent_app, "media_viewer_interface", None)
            if viewer:
                viewer.abrir_midia(caminho, tipo_midia, pasta_origem)
            else:
                # Fallback: abre no sistema
                os.startfile(caminho)
    
    def _ir_para_downloads(self):
        try:
            self.parent_app.switchTo(self.parent_app.downloads_interface)
        except Exception:
            pass
    
    def _abrir_pasta_downloads(self):
        pasta = resolver_pasta_config(self.parent_app.config.get("pasta_downloads", ""))
        if os.path.exists(pasta):
            os.startfile(pasta)
    
    def _abrir_logs(self):
        LogsDialog(self.parent_app).exec()
    
    def showEvent(self, event):
        """Ao mostrar o dashboard, atualiza estatísticas SEM re-varrer a biblioteca."""
        super().showEvent(event)
        # NÃO chama _atualizar_estatisticas aqui para evitar re-varredura
        # A varredura já foi feita no splash screen

# ------------------------------------------------------------------------------
# 8.2 TELA: DOWNLOADS
# ------------------------------------------------------------------------------
class DownloadsInterface(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("downloadsInterface")
        self.parent_app = parent
        self.workers_download = []
        self.workers_metadata = []
        self.contador_id = 1
        self.cartoes_fila = {}
        self.cartoes_concluidos = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(30, 20, 30, 30)

        # Cabeçalho de entrada de URL / Magnet / Torrent
        header = QWidget(self)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)

        self.entry_url = LineEdit(self)
        self.entry_url.setPlaceholderText(ui('Cole a URL, link magnet:? ou caminho de .torrent aqui...'))
        self.entry_url.setFixedHeight(36)
        self.entry_url.returnPressed.connect(self._adicionar_url)
        header_layout.addWidget(self.entry_url, stretch=1)

        self.btn_torrent = PushButton(FluentIcon.DOCUMENT, ".TORRENT", self)
        self.btn_torrent.setFixedHeight(36)
        self.btn_torrent.setToolTip(ui('Selecionar arquivo .torrent'))
        self.btn_torrent.clicked.connect(self._selecionar_arquivo_torrent)
        header_layout.addWidget(self.btn_torrent)

        self.btn_add = PrimaryPushButton("ADD", self)
        self.btn_add.setFixedHeight(36)
        self.btn_add.clicked.connect(self._adicionar_url)
        header_layout.addWidget(self.btn_add)

        self.btn_baixar = PushButton(ui('BAIXAR'), self)
        self.btn_baixar.setFixedHeight(36)
        self.btn_baixar.clicked.connect(self._baixar_selecionados)
        header_layout.addWidget(self.btn_baixar)

        layout.addWidget(header)

        # Abas: Fila e Concluídos
        self.tabs = TabWidget(self)
        self.tabs.setTabsClosable(False)

        self.aba_fila = QWidget()
        fila_layout = QVBoxLayout(self.aba_fila)
        fila_layout.setContentsMargins(10, 10, 10, 10)

        self.lbl_info_fila = StrongBodyLabel(ui('0 itens na fila • 0 selecionados'), self)
        fila_layout.addWidget(self.lbl_info_fila)

        self.lista_fila = ListWidget(self)
        self.lista_fila.setSpacing(4)
        fila_layout.addWidget(self.lista_fila)
        self.tabs.addTab(self.aba_fila, ui('📥 Fila'))

        self.aba_concluidos = QWidget()
        concluidos_layout = QVBoxLayout(self.aba_concluidos)
        concluidos_layout.setContentsMargins(10, 10, 10, 10)

        header_concluidos = QHBoxLayout()
        header_concluidos.setContentsMargins(0, 0, 0, 0)
        self.lbl_info_concluidos = StrongBodyLabel(ui('0 finalizados'), self)
        header_concluidos.addWidget(self.lbl_info_concluidos)
        header_concluidos.addStretch()

        self.btn_limpar_concluidos = PushButton(FluentIcon.DELETE, ui('Limpar'), self)
        self.btn_limpar_concluidos.setFixedHeight(28)
        self.btn_limpar_concluidos.clicked.connect(self._menu_limpar_concluidos)
        header_concluidos.addWidget(self.btn_limpar_concluidos)
        concluidos_layout.addLayout(header_concluidos)

        self.lista_concluidos = ListWidget(self)
        self.lista_concluidos.setSpacing(4)
        concluidos_layout.addWidget(self.lista_concluidos)
        self.tabs.addTab(self.aba_concluidos, ui('✅ Concluídos'))

        layout.addWidget(self.tabs, stretch=1)

        # Progresso geral
        self.barra_geral = ProgressBar(self)
        self.barra_geral.setValue(0)
        layout.addWidget(self.barra_geral)

        self.lbl_percentual_geral = CaptionLabel("0%  •  0/0 finalizados", self)
        layout.addWidget(self.lbl_percentual_geral)

        # Remove o botão "+" da TabBar (não faz nada e não é necessário)
        self._ocultar_botao_nova_aba()

    def _selecionar_arquivo_torrent(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Selecionar arquivo .torrent", pasta_aplicativo(), "Arquivos Torrent (*.torrent)"
        )
        if caminho:
            self.entry_url.setText(caminho)
            self._adicionar_url()

    def _ocultar_botao_nova_aba(self):
            """Remove/oculta o botão '+' da TabBar das abas Fila/Concluídos."""
            try:
                tab_bar = getattr(self.tabs, "tabBar", None)
                if callable(tab_bar):
                    tab_bar = tab_bar()
                if tab_bar is not None:
                    if hasattr(tab_bar, "setAddButtonVisible"):
                        tab_bar.setAddButtonVisible(False)
                    if hasattr(tab_bar, "addButton"):
                        btn = tab_bar.addButton
                        if callable(btn):
                            btn = btn()
                        if btn is not None:
                            btn.hide()
                            btn.setVisible(False)
                    from PyQt6.QtWidgets import QToolButton
                    for btn in tab_bar.findChildren(QToolButton):
                        icon_name = ""
                        try:
                            if btn.icon() and hasattr(btn.icon(), "name"):
                                icon_name = btn.icon().name()
                        except Exception:
                            icon_name = ""
                        texto = (btn.text() or "").strip()
                        if texto == "+" or "add" in icon_name.lower():
                            btn.hide()
                            btn.setVisible(False)
                            btn.setEnabled(False)
            except Exception as e:
                print(f"[Downloads] aviso ao ocultar botão '+': {e}")

    def _adicionar_url(self):
        url = self.entry_url.text().strip()
        if not url:
            InfoBar.warning(title="URL vazia", content="Cole um link válido.", parent=self, duration=2000)
            return
        for cartao in self.cartoes_fila.values():
            if cartao["dados"].get("url") == url:
                InfoBar.warning(title="Duplicado", content="Essa URL já está na fila.", parent=self, duration=2000)
                return

        # Pasta padrão: a pasta raiz principal configurada em Preferências
        valor_pasta = self.parent_app.config.get("pasta_downloads", "") if self.parent_app else ""
        pasta_padrao = resolver_pasta_config(valor_pasta)

        dialog = AdicionarDownloadDialog(
            url, pasta_padrao, parent_app=self.parent_app, parent=(self.parent_app or self)
        )
        if not dialog.exec():
            return
        cfg = dialog.obter_configuracao()
        url = cfg["url"]
        if not url:
            return

        # O link pode ter sido editado na janela: confere duplicidade de novo
        for cartao in self.cartoes_fila.values():
            if cartao["dados"].get("url") == url:
                InfoBar.warning(title="Duplicado", content="Essa URL já está na fila.", parent=self, duration=2000)
                return

        pasta_destino = cfg["pasta_destino"]
        try:
            os.makedirs(pasta_destino, exist_ok=True)
        except Exception as e:
            InfoBar.error(
                title="Pasta inválida", content=f"Não foi possível usar a pasta: {e}",
                parent=self, duration=3000
            )
            return

        eh_torrent = eh_torrent_ou_magnet(url)

        item_id = self.contador_id
        self.contador_id += 1
        dados = {
            "id": item_id,
            "url": url,
            "titulo": "Analisando...",
            "status": "Aguardando",
            "progresso": 0.0,
            "caminho": None,
            "erro": None,
            "worker": None,
            "pasta_destino": pasta_destino,
            "arquivos_torrent": None,
            "tags_pre": cfg["tags"],
            # Links comuns só começam depois de conhecer o título (nome do arquivo)
            "iniciar_apos_metadados": not eh_torrent,
        }
        self._criar_item_fila(dados)
        self.entry_url.clear()
        self._atualizar_info_fila()
        notificar_status(self, f"Analisando metadados: {url[:60]}...", None)

        meta_worker = MetadataWorker(item_id, url, parent=self)
        meta_worker.metadados_prontos.connect(self._receber_metadados)
        meta_worker.erro_metadados.connect(self._erro_metadados)
        self.workers_metadata.append(meta_worker)
        meta_worker.start()

        if eh_torrent:
            self._iniciar_item_especifico(item_id, forcar_inicio=False)

        InfoBar.success(
            title="Adicionado",
            content=(f"Download iniciado (ID {item_id})." if eh_torrent
                     else f"Item adicionado (ID {item_id}). O download começa ao ler os metadados."),
            parent=self, position=InfoBarPosition.BOTTOM_RIGHT, duration=1800
        )

    def _criar_item_fila(self, dados):
        item_widget = QWidget()
        item_layout = QHBoxLayout(item_widget)
        item_layout.setContentsMargins(8, 6, 8, 6)
        item_layout.setSpacing(10)

        checkbox = CheckBox(self)
        checkbox.setChecked(True)
        checkbox.stateChanged.connect(self._atualizar_info_fila)
        item_layout.addWidget(checkbox)

        coluna_esq = QWidget()
        coluna_esq.setFixedWidth(120)
        coluna_esq.setStyleSheet(estilo_tema("background: transparent;"))
        lay_esq = QVBoxLayout(coluna_esq)
        lay_esq.setContentsMargins(0, 0, 0, 0)
        lay_esq.setSpacing(4)

        lbl_thumb = QLabel(self)
        lbl_thumb.setFixedSize(120, 68)
        lbl_thumb.setStyleSheet(estilo_tema("background-color: #334155; border-radius: 4px; color: #94a3b8;"))
        lbl_thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_thumb.setText("🧲" if eh_torrent_ou_magnet(dados["url"]) else "⏳")
        lay_esq.addWidget(lbl_thumb)

        barra_row = QWidget()
        barra_row.setStyleSheet(estilo_tema("background: transparent;"))
        barra_row_layout = QHBoxLayout(barra_row)
        barra_row_layout.setContentsMargins(0, 0, 0, 0)
        barra_row_layout.setSpacing(4)
        barra = ProgressBar(self)
        barra.setFixedWidth(90)
        barra.setFixedHeight(14)
        barra.setValue(0)
        barra_row_layout.addWidget(barra)
        lbl_percent = CaptionLabel("0%", self)
        lbl_percent.setFixedWidth(32)
        lbl_percent.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_percent.setStyleSheet(estilo_tema("color: #94a3b8;"))
        barra_row_layout.addWidget(lbl_percent)
        lay_esq.addWidget(barra_row)
        item_layout.addWidget(coluna_esq)

        info_widget = QWidget()
        info_widget.setStyleSheet(estilo_tema("background: transparent;"))
        info_layout = QVBoxLayout(info_widget)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(2)
        lbl_titulo = StrongBodyLabel(dados["titulo"], self)
        lbl_titulo.setWordWrap(False)
        info_layout.addWidget(lbl_titulo)
        lbl_meta = CaptionLabel(ui('Aguardando metadados...'), self)
        lbl_meta.setStyleSheet(estilo_tema("color: #94a3b8;"))
        info_layout.addWidget(lbl_meta)
        lbl_url = CaptionLabel(dados["url"], self)
        lbl_url.setStyleSheet(estilo_tema("color: #64748b;"))
        lbl_url.setWordWrap(False)
        info_layout.addWidget(lbl_url)
        item_layout.addWidget(info_widget, stretch=1)

        item_widget.contextMenuEvent = lambda e, iid=dados["id"]: self._menu_fila(e, iid)

        qlist_item = QListWidgetItem(self.lista_fila)
        qlist_item.setSizeHint(QSize(0, 110))
        self.lista_fila.addItem(qlist_item)
        self.lista_fila.setItemWidget(qlist_item, item_widget)
        self.cartoes_fila[dados["id"]] = {
            "widget": item_widget,
            "qlist_item": qlist_item,
            "checkbox": checkbox,
            "lbl_thumb": lbl_thumb,
            "lbl_titulo": lbl_titulo,
            "lbl_meta": lbl_meta,
            "lbl_url": lbl_url,
            "barra": barra,
            "lbl_percent": lbl_percent,
            "dados": dados
        }

    def _atualizar_info_fila(self):
        total = len(self.cartoes_fila)
        selecionados = sum(1 for c in self.cartoes_fila.values() if c["checkbox"].isChecked())
        self.lbl_info_fila.setText(f"{total} itens na fila • {selecionados} selecionados")

    def _receber_metadados(self, item_id, meta):
        if item_id not in self.cartoes_fila:
            return
        cartao = self.cartoes_fila[item_id]
        titulo_atual = cartao["dados"].get("titulo")
        titulo_final = titulo_atual if (titulo_atual and titulo_atual != "Analisando...") else meta["titulo"]
        cartao["lbl_titulo"].setText(titulo_final)
        cartao["dados"]["titulo"] = titulo_final
        meta_texto = f"{meta['resolucao']} • {meta['duracao']} • {meta['tamanho']}"
        cartao["lbl_meta"].setText(meta_texto)
        cartao["dados"]["meta_texto"] = meta_texto
        notificar_status(self, f"Pronto na fila: {titulo_final[:60]}", None)
        if meta.get("thumb_data"):
            try:
                img = Image.open(BytesIO(meta["thumb_data"])).convert("RGB")
                img.thumbnail((120, 68), Image.Resampling.LANCZOS)
                fundo = Image.new("RGB", (120, 68), (51, 65, 85))
                fundo.paste(img, ((120 - img.width) // 2, (68 - img.height) // 2))
                buffer = BytesIO()
                fundo.save(buffer, format="JPEG")
                buffer.seek(0)
                pixmap = QPixmap()
                pixmap.loadFromData(buffer.read())
                cartao["lbl_thumb"].setPixmap(pixmap)
                cartao["lbl_thumb"].setText("")
                cartao["dados"]["thumb_pixmap"] = pixmap
            except Exception as e:
                print(f"Erro ao processar thumbnail: {e}")

        # Veio da janela "Adicionar download": agora que o título é conhecido, inicia o download
        if cartao["dados"].get("iniciar_apos_metadados"):
            cartao["dados"]["iniciar_apos_metadados"] = False
            self._iniciar_item_especifico(item_id, forcar_inicio=False)

    def _erro_metadados(self, item_id, erro):
        if item_id in self.cartoes_fila:
            cartao = self.cartoes_fila[item_id]
            texto_erro = str(erro or "Erro ao analisar")
            cartao["lbl_titulo"].setText(cartao["dados"].get("url") or "Erro ao analisar")
            cartao["lbl_meta"].setText(texto_erro[:120])
            cartao["lbl_meta"].setStyleSheet(estilo_tema("color: #ef4444;"))
            cartao["dados"]["erro"] = texto_erro
            notificar_status(self, f"Falha nos metadados: {texto_erro[:60]}", None)
            if "Unsupported URL" in texto_erro:
                self.mover_para_concluidos(item_id, sucesso=False, erro=texto_erro, caminho=None)
            elif cartao["dados"].get("iniciar_apos_metadados"):
                # Sem metadados, tenta baixar mesmo assim (o arquivo usa um nome genérico)
                cartao["dados"]["iniciar_apos_metadados"] = False
                self._iniciar_item_especifico(item_id, forcar_inicio=False)

    def _iniciar_item_especifico(self, item_id, forcar_inicio=False):
        if item_id not in self.cartoes_fila:
            return
        cartao = self.cartoes_fila[item_id]
        dados = cartao["dados"]
        worker_existente = dados.get("worker")
        if worker_existente and worker_existente.isRunning():
            return

        qualidade = self.parent_app.config.get("qualidade", "Melhor") if self.parent_app else "Melhor"
        pasta_downloads = dados.get("pasta_destino")
        if not pasta_downloads:
            pasta_downloads = self.parent_app.config.get("pasta_downloads", "Downloads") if self.parent_app else "Downloads"
            if not os.path.isabs(pasta_downloads):
                pasta_downloads = os.path.join(pasta_aplicativo(), pasta_downloads)
        os.makedirs(pasta_downloads, exist_ok=True)

        dados["status"] = "Forçado" if forcar_inicio else "Baixando"
        dados["forcar_inicio"] = forcar_inicio
        cartao["lbl_percent"].setText("0%")
        cartao["checkbox"].setChecked(False)
        cartao["checkbox"].setEnabled(False)

        if forcar_inicio:
            cartao["widget"].setStyleSheet(f"border-left: 3px solid {ACCENT_GREEN}; background: transparent;")
            cartao["lbl_meta"].setText("⚡ Force Start ativado — iniciando imediatamente...")
            cartao["lbl_meta"].setStyleSheet(f"color: {ACCENT_GREEN};")

        worker = DownloadWorker(
            item_id=dados["id"],
            url=dados["url"],
            titulo_inicial=dados["titulo"],
            pasta_downloads=pasta_downloads,
            qualidade=qualidade,
            forcar_inicio=forcar_inicio,
            parent=self
        )
        worker.progresso.connect(self._atualizar_progresso_item)
        worker.concluido.connect(self._finalizar_download)
        dados["worker"] = worker
        self.workers_download.append(worker)
        worker.start()
        self._atualizar_info_fila()

    def _forcar_inicio_torrent(self, item_id):
        if item_id not in self.cartoes_fila:
            return
        dados = self.cartoes_fila[item_id]["dados"]
        self._iniciar_item_especifico(item_id, forcar_inicio=True)
        notificar_status(self, f"Force Start: {dados.get('titulo', 'Torrent')[:55]}", 0)
        InfoBar.success(
            title="Force Start",
            content=f"'{dados.get('titulo', 'Torrent')}' iniciado com prioridade.",
            parent=self, position=InfoBarPosition.BOTTOM_RIGHT, duration=2000
        )

    def _baixar_selecionados(self):
        selecionados = [c for c in self.cartoes_fila.values() if c["checkbox"].isChecked()]
        if not selecionados:
            InfoBar.warning(
                title="Nada selecionado",
                content="Marque pelo menos um item na fila.",
                parent=self, position=InfoBarPosition.TOP, duration=2000
            )
            return

        for cartao in selecionados:
            self._iniciar_item_especifico(cartao["dados"]["id"], forcar_inicio=False)

        notificar_status(self, f"Iniciando {len(selecionados)} download(s)...", 0)
        InfoBar.success(
            title="Download iniciado",
            content=f"{len(selecionados)} item(ns) em processamento.",
            parent=self, position=InfoBarPosition.BOTTOM_RIGHT, duration=2000
        )
        self._atualizar_info_fila()

    def _escolher_pasta_destino(self, item_id):
        if item_id not in self.cartoes_fila:
            return
        dialog = EscolherPastaDestinoDialog(
            pasta_raiz=self.parent_app.config.get("pasta_downloads", "Downloads"),
            parent=self
        )
        if dialog.exec() and dialog.pasta_escolhida:
            self.cartoes_fila[item_id]["dados"]["pasta_destino"] = dialog.pasta_escolhida
            InfoBar.success(
                title="Pasta definida",
                content=f"Download irá para: {os.path.basename(dialog.pasta_escolhida)}",
                parent=self, duration=2000
            )

    def _adicionar_tags_pre_download(self, item_id):
        """Define tags que serão aplicadas automaticamente após o download concluir."""
        if item_id not in self.cartoes_fila:
            return
        tags_atuais = self.cartoes_fila[item_id]["dados"].get("tags_pre", "")
        novas_tags, ok = QInputDialog.getText(
            self, "Tags para aplicar após download",
            "Tags (separadas por vírgula). Serão aplicadas quando o download terminar:",
            text=tags_atuais
        )
        if ok:
            self.cartoes_fila[item_id]["dados"]["tags_pre"] = novas_tags.strip()
            InfoBar.success(
                title="Tags definidas",
                content=f"Tags '{novas_tags.strip()}' serão aplicadas ao concluir.",
                parent=self, duration=2000
            )

    def _atualizar_progresso_item(self, item_id, percentual, status):
        if item_id in self.cartoes_fila:
            cartao = self.cartoes_fila[item_id]
            pct = int(percentual)
            cartao["barra"].setValue(pct)
            cartao["lbl_percent"].setText(f"{pct}%")
            cartao["dados"]["progresso"] = percentual
            cartao["dados"]["status"] = status
            titulo = cartao["dados"].get("titulo", "Item")
            notificar_status(self, f"{status} — {titulo[:45]} ({pct}%)", pct)

    def _finalizar_download(self, item_id, sucesso, caminho, erro):
        if item_id in self.cartoes_fila:
            dados = self.cartoes_fila[item_id]["dados"]
            titulo = dados["titulo"]
            tags_pre = dados.get("tags_pre", "")
            self.mover_para_concluidos(item_id, sucesso, erro if not sucesso else None, caminho)
            if sucesso and caminho:
                self._adicionar_ao_banco(caminho, titulo, tags_pre)
                notificar_status(self, f"Concluído: {titulo[:55]}", None)
            else:
                notificar_status(self, f"Falha no download: {titulo[:50]}", None)

    def _adicionar_ao_banco(self, caminho, titulo, tags_pre=""):
        try:
            time.sleep(0.5)
            conn = conectar_db()
            cursor = conn.cursor()
            tamanho = os.path.getsize(caminho) if os.path.isfile(caminho) else 0
            ext = os.path.splitext(caminho)[1].lower()
            if ext in ['.mp4', '.mkv', '.avi', '.mov']:
                tipo = "video"
            elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
                tipo = "foto"
            elif ext in ['.mp3', '.wav', '.ogg', '.m4a']:
                tipo = "audio"
            elif os.path.isdir(caminho):
                tipo = "pasta"
            else:
                tipo = "video"
            data_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                "INSERT OR REPLACE INTO midias (caminho, nome, tipo, tamanho, tags, data_adicionado) VALUES (?, ?, ?, ?, ?, ?)",
                (caminho, titulo, tipo, tamanho, tags_pre, data_agora)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Erro ao salvar no banco: {e}")

    def mover_para_concluidos(self, item_id, sucesso=True, erro=None, caminho=None):
        if item_id not in self.cartoes_fila:
            return
        cartao = self.cartoes_fila.pop(item_id)
        dados = cartao["dados"]
        dados["status"] = "Concluído" if sucesso else "Falhou"
        dados["erro"] = erro
        dados["caminho"] = caminho
        row = self.lista_fila.row(cartao["qlist_item"])
        if row >= 0:
            self.lista_fila.takeItem(row)

        manter_meta = self.parent_app.config.get("manter_metadados_concluidos", True)
        item_widget = QWidget()
        item_layout = QHBoxLayout(item_widget)
        item_layout.setContentsMargins(8, 6, 8, 6)
        item_layout.setSpacing(10)
        item_widget.setStyleSheet(estilo_tema("background: transparent;"))

        lbl_icone = StrongBodyLabel("✅" if sucesso else "❌", self)
        item_layout.addWidget(lbl_icone)

        if manter_meta and dados.get("thumb_pixmap") and not dados["thumb_pixmap"].isNull():
            lbl_thumb = QLabel(self)
            lbl_thumb.setFixedSize(120, 68)
            lbl_thumb.setScaledContents(True)
            lbl_thumb.setStyleSheet(estilo_tema("border-radius: 4px;"))
            lbl_thumb.setPixmap(dados["thumb_pixmap"])
            item_layout.addWidget(lbl_thumb)

        info_widget = QWidget()
        info_layout = QVBoxLayout(info_widget)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(2)
        lbl_titulo = StrongBodyLabel(dados["titulo"], self)
        aplicar_tema_label(lbl_titulo)
        info_layout.addWidget(lbl_titulo)
        if manter_meta and dados.get("meta_texto"):
            lbl_meta = CaptionLabel(dados["meta_texto"], self)
            aplicar_tema_label(lbl_meta, secundaria=True)
            info_layout.addWidget(lbl_meta)
        lbl_status = CaptionLabel(dados["status"], self)
        lbl_status.setStyleSheet("color: #10b981;" if sucesso else "color: #ef4444;")
        info_layout.addWidget(lbl_status)
        item_layout.addWidget(info_widget, stretch=1)

        if not sucesso and erro:
            btn_log = PushButton("LOG", self)
            btn_log.setFixedWidth(60)
            btn_log.clicked.connect(lambda: self._mostrar_log(erro))
            item_layout.addWidget(btn_log)
        if sucesso and caminho:
            btn_abrir = PushButton(ui('ABRIR'), self)
            btn_abrir.setFixedWidth(70)
            btn_abrir.clicked.connect(lambda: os.startfile(caminho) if os.path.exists(caminho) else None)
            item_layout.addWidget(btn_abrir)

        item_widget.contextMenuEvent = lambda e, iid=item_id: self._menu_concluido(e, iid)
        qlist_item = QListWidgetItem(self.lista_concluidos)
        qlist_item.setSizeHint(item_widget.sizeHint())
        self.lista_concluidos.addItem(qlist_item)
        self.lista_concluidos.setItemWidget(qlist_item, item_widget)
        self.cartoes_concluidos[item_id] = {
            "widget": item_widget,
            "qlist_item": qlist_item,
            "dados": dados
        }
        self.lbl_info_concluidos.setText(f"{len(self.cartoes_concluidos)} finalizados")
        self._atualizar_barra_geral()

    def _menu_concluido(self, event, item_id):
        if item_id not in self.cartoes_concluidos:
            return
        dados = self.cartoes_concluidos[item_id]["dados"]
        menu = QMenu(self)
        menu.setStyleSheet(estilo_tema("background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;"))
        if dados.get("caminho") and os.path.exists(dados["caminho"]):
            act_abrir = QAction(ui('▶ Abrir'),  self)
            act_abrir.triggered.connect(lambda: os.startfile(dados["caminho"]))
            menu.addAction(act_abrir)
            pasta_alvo = dados["caminho"] if os.path.isdir(dados["caminho"]) else os.path.dirname(dados["caminho"])
            act_pasta = QAction(ui('📂 Abrir Pasta'),  self)
            act_pasta.triggered.connect(lambda: os.startfile(pasta_alvo))
            menu.addAction(act_pasta)
            menu.addSeparator()
        act_excluir = QAction(ui('🗑️ Excluir da lista'),  self)
        act_excluir.triggered.connect(lambda: self._excluir_concluido(item_id))
        menu.addAction(act_excluir)
        menu.exec(event.globalPos())

    def _excluir_concluido(self, item_id):
        if item_id not in self.cartoes_concluidos:
            return
        cartao = self.cartoes_concluidos.pop(item_id)
        row = self.lista_concluidos.row(cartao["qlist_item"])
        if row >= 0:
            self.lista_concluidos.takeItem(row)
        self.lbl_info_concluidos.setText(f"{len(self.cartoes_concluidos)} finalizados")
        self._atualizar_barra_geral()
        InfoBar.success(title="Removido", content="Entrada removida da lista.", parent=self, duration=1500)

    def _menu_limpar_concluidos(self):
        if not self.cartoes_concluidos:
            InfoBar.warning(title="Vazio", content="Não há itens para limpar.", parent=self, duration=1500)
            return
        menu = QMenu(self)
        menu.setStyleSheet(estilo_tema("background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;"))
        act_tudo = QAction(ui('🧹 Limpar tudo'),  self)
        act_tudo.triggered.connect(lambda: self._limpar_concluidos("tudo"))
        act_sucesso = QAction(ui('✅ Limpar concluídos'),  self)
        act_sucesso.triggered.connect(lambda: self._limpar_concluidos("sucesso"))
        act_falha = QAction(ui('❌ Limpar falhas'),  self)
        act_falha.triggered.connect(lambda: self._limpar_concluidos("falha"))
        menu.addAction(act_tudo)
        menu.addAction(act_sucesso)
        menu.addAction(act_falha)
        menu.exec(self.btn_limpar_concluidos.mapToGlobal(self.btn_limpar_concluidos.rect().bottomLeft()))

    def _limpar_concluidos(self, modo):
        alvos = []
        for iid, cartao in self.cartoes_concluidos.items():
            status = cartao["dados"].get("status", "")
            if modo == "tudo":
                alvos.append(iid)
            elif modo == "sucesso" and status == "Concluído":
                alvos.append(iid)
            elif modo == "falha" and status == "Falhou":
                alvos.append(iid)
        for iid in alvos:
            cartao = self.cartoes_concluidos.pop(iid)
            row = self.lista_concluidos.row(cartao["qlist_item"])
            if row >= 0:
                self.lista_concluidos.takeItem(row)
        self.lbl_info_concluidos.setText(f"{len(self.cartoes_concluidos)} finalizados")
        self._atualizar_barra_geral()
        InfoBar.success(title="Limpo", content=f"{len(alvos)} entrada(s) removida(s).", parent=self, duration=1500)

    def _mostrar_log(self, erro):
        MessageBox(title="Log de Erro", content=str(erro)[:500], parent=self).exec()

    def _atualizar_barra_geral(self):
        total = len(self.cartoes_fila) + len(self.cartoes_concluidos)
        if total == 0:
            self.barra_geral.setValue(0)
            self.lbl_percentual_geral.setText("0%  •  0/0 finalizados")
            return
        concluidos = len(self.cartoes_concluidos)
        percentual = int((concluidos / total) * 100)
        self.barra_geral.setValue(percentual)
        self.lbl_percentual_geral.setText(f"{percentual}%  •  {concluidos}/{total} finalizados")

    def _menu_fila(self, event, item_id):
        if item_id not in self.cartoes_fila:
            return
        dados = self.cartoes_fila[item_id]["dados"]
        menu = QMenu(self)
        menu.setStyleSheet(estilo_tema("background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;"))

        if eh_torrent_ou_magnet(dados.get("url", "")):
            act_force = QAction("⚡ Force Start", self)
            act_force.triggered.connect(lambda: self._forcar_inicio_torrent(item_id))
            menu.addAction(act_force)
            menu.addSeparator()

        act_tirar = QAction(ui('❌ Tirar da fila'),  self)
        act_tirar.triggered.connect(lambda: self._tirar_da_fila(item_id))
        menu.addAction(act_tirar)

        if dados.get("status") == "Aguardando":
            menu.addSeparator()
            act_pasta = QAction(ui('📂 Escolher pasta de destino...'),  self)
            act_pasta.triggered.connect(lambda: self._escolher_pasta_destino(item_id))
            menu.addAction(act_pasta)
            act_tags = QAction(ui('🏷️ Adicionar tags...'),  self)
            act_tags.triggered.connect(lambda: self._adicionar_tags_pre_download(item_id))
            menu.addAction(act_tags)

        menu.exec(event.globalPos())

    def _tirar_da_fila(self, item_id):
        if item_id not in self.cartoes_fila:
            return
        cartao = self.cartoes_fila[item_id]
        worker = cartao["dados"].get("worker")
        if worker and worker.isRunning():
            worker.cancelar()
        row = self.lista_fila.row(cartao["qlist_item"])
        if row >= 0:
            self.lista_fila.takeItem(row)
        self.cartoes_fila.pop(item_id, None)
        self._atualizar_info_fila()
        self._atualizar_barra_geral()
        InfoBar.success(title="Removido", content="Item retirado da fila.", parent=self, duration=1500)
# ------------------------------------------------------------------------------
# 8.3 TELA: BIBLIOTECA
# ------------------------------------------------------------------------------
class BibliotecaInterface(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("bibliotecaInterface")
        self.setStyleSheet(estilo_tema("QWidget#bibliotecaInterface { background: transparent; }"))
        self.parent_app = parent

        # pasta_atual pode ser:
        #   - None            → estamos na raiz virtual (quando há 2+ raízes)
        #   - caminho string  → estamos dentro de uma raiz específica
        self.pasta_atual = self._pasta_raiz() if len(self._pastas_raiz()) == 1 else None

        self.filtro_tipo = "tudo"
        self.filtro_tag = None
        self.workers_thumbs = []
        self.itens_selecionados = set()
        self.ultimo_selecionado = None
        self.termo_busca = ""
        self._arvore_assinatura = None

        layout_raiz = QHBoxLayout(self)
        layout_raiz.setContentsMargins(0, 0, 0, 0)
        layout_raiz.setSpacing(0)

        # ---------------- Painel esquerdo: árvore de pastas (sempre visível) ----------------
        painel_arvore = QWidget(self)
        painel_arvore.setObjectName("painelArvorePastas")
        painel_arvore.setFixedWidth(250)
        painel_arvore.setStyleSheet(f"""
            QWidget#painelArvorePastas {{
                background-color: {FLUENT_BARRA};
                border-right: 1px solid {FLUENT_BORDA};
            }}
        """)
        layout_arvore = QVBoxLayout(painel_arvore)
        layout_arvore.setContentsMargins(8, 14, 8, 8)
        layout_arvore.setSpacing(8)

        lbl_pastas = StrongBodyLabel(ui('Pastas'), painel_arvore)
        lbl_pastas.setStyleSheet(f"color: {FLUENT_TEXTO}; background: transparent; margin-left: 6px;")
        layout_arvore.addWidget(lbl_pastas)

        try:
            from qfluentwidgets import TreeWidget
            self.arvore = TreeWidget(painel_arvore)
        except Exception:
            self.arvore = QTreeWidget(painel_arvore)
        self.arvore.setHeaderHidden(True)
        self.arvore.setIndentation(16)
        self.arvore.setEditTriggers(QTreeWidget.EditTrigger.NoEditTriggers)
        self.arvore.itemExpanded.connect(self._ao_expandir_item_arvore)
        self.arvore.itemClicked.connect(self._ao_clicar_item_arvore)
        layout_arvore.addWidget(self.arvore, stretch=1)

        layout_raiz.addWidget(painel_arvore)

        # ---------------- Área de conteúdo (à direita) ----------------
        conteudo = QWidget(self)
        layout_principal = QVBoxLayout(conteudo)
        layout_principal.setContentsMargins(20, 20, 20, 20)
        layout_principal.setSpacing(15)
        layout_raiz.addWidget(conteudo, stretch=1)

        # Barra de navegação superior
        barra_nav = QWidget(conteudo)
        layout_nav = QHBoxLayout(barra_nav)
        layout_nav.setContentsMargins(0, 0, 0, 0)

        self.btn_voltar = ToolButton(FluentIcon.LEFT_ARROW, self)
        self.btn_voltar.setFixedSize(32, 32)
        self.btn_voltar.setIconSize(QSize(14, 14))
        self.btn_voltar.setToolTip(ui('Voltar'))
        self.btn_voltar.clicked.connect(self._voltar_pasta)
        layout_nav.addWidget(self.btn_voltar)

        self.lbl_caminho = SubtitleLabel(ui('Biblioteca'), self)
        layout_nav.addWidget(self.lbl_caminho, stretch=1)

        self.btn_atualizar = PushButton(FluentIcon.UPDATE, ui('Atualizar'), self)
        self.btn_atualizar.clicked.connect(self._atualizar_biblioteca)
        layout_nav.addWidget(self.btn_atualizar)

        self.btn_menu = ToolButton(FluentIcon.MENU, self)
        self.btn_menu.setFixedSize(34, 34)
        self.btn_menu.setToolTip("Menu")
        self.btn_menu.clicked.connect(self._abrir_menu_principal)
        layout_nav.addWidget(self.btn_menu)

        layout_principal.addWidget(barra_nav)

        # Barra de filtros ativos
        self.barra_filtros = QWidget(self)
        self.layout_filtros = QHBoxLayout(self.barra_filtros)
        self.layout_filtros.setContentsMargins(0, 0, 0, 0)
        self.lbl_filtro_ativo = BodyLabel("", self)
        self.lbl_filtro_ativo.setStyleSheet(estilo_tema("color: #2563eb; font-weight: bold;"))
        self.layout_filtros.addWidget(self.lbl_filtro_ativo)
        self.btn_limpar_busca = PushButton(ui('Limpar'), self)
        self.btn_limpar_busca.setFixedHeight(28)
        self.btn_limpar_busca.setVisible(False)
        self.btn_limpar_busca.clicked.connect(self._limpar_busca)
        self.layout_filtros.addWidget(self.btn_limpar_busca)
        self.layout_filtros.addStretch()
        layout_principal.addWidget(self.barra_filtros)

        # Área de grade (FlowLayout)
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet(estilo_tema("QScrollArea { border: none; background: transparent; }"))

        self.container_grid = QWidget()
        self.container_grid.setStyleSheet(estilo_tema("background: transparent;"))
        self.flow_layout = FlowLayout(self.container_grid, needAni=False)
        self.flow_layout.setContentsMargins(0, 0, 0, 0)
        self.flow_layout.setVerticalSpacing(15)
        self.flow_layout.setHorizontalSpacing(15)

        self.scroll_area.setWidget(self.container_grid)
        layout_principal.addWidget(self.scroll_area, stretch=1)

        # Atalhos do menu (valem enquanto a Biblioteca estiver visível)
        atalhos = [
            ("Right", lambda: self._navegar_arquivo("proximo")),
            ("Left", lambda: self._navegar_arquivo("anterior")),
            ("Home", lambda: self._navegar_arquivo("primeiro")),
            ("End", lambda: self._navegar_arquivo("ultimo")),
            ("Ctrl+G", self._ir_para_arquivo),
            ("D", self._acao_abrir_com),
            ("Ctrl+P", self._acao_imprimir),
            ("L", self._acao_abrir_local),
            ("F2", self._acao_renomear),
            ("Alt+Return", self._acao_propriedades),
        ]
        for tecla, funcao in atalhos:
            QShortcut(QKeySequence(tecla), self, activated=funcao)

        self._carregar_pasta(self.pasta_atual)

    def _pasta_raiz(self):
        """Retorna a pasta raiz PRINCIPAL (a primeira configurada)."""
        return resolver_pasta_config(self.parent_app.config.get("pasta_downloads", ""))

    def _pastas_raiz(self):
        """Retorna a lista de todas as raízes configuradas (principal + extra)."""
        return pastas_raiz_biblioteca(self.parent_app.config)

    def _eh_raiz_virtual(self):
        """True se estamos na raiz virtual (mostrando as 2 raízes como cards)."""
        return self.pasta_atual is None and len(self._pastas_raiz()) > 1

    def _eh_pasta_raiz(self, caminho=None):
            """Retorna True se o caminho informado (ou pasta_atual) for uma das pastas raiz."""
            alvo = caminho if caminho is not None else self.pasta_atual
            if not alvo:
                return False
            alvo_norm = os.path.normcase(os.path.normpath(alvo))
            for raiz in self._pastas_raiz():
                if os.path.normcase(os.path.normpath(raiz)) == alvo_norm:
                    return True
            return False

    def _atualizar_estado_botao_voltar(self):
        """Define se o botão voltar deve estar habilitado e qual tooltip mostrar.
        
        Regras:
        - Em busca: sempre habilitado (volta para a tela de pesquisa)
        - Em subpasta (não é raiz): habilitado (volta para o diretório pai)
        - Em raiz específica com 2+ raízes configuradas: habilitado (volta para a raiz virtual)
        - Na raiz virtual ou raiz única: desabilitado (não há para onde voltar)
        """
        em_busca = bool(getattr(self, "termo_busca", ""))
        
        # Pode voltar se estiver em busca
        pode_voltar = em_busca
        
        # Pode voltar se estiver dentro de alguma pasta (não None)
        if not pode_voltar and self.pasta_atual is not None:
            if not self._eh_pasta_raiz():
                # Está em subpasta → volta para o pai
                pode_voltar = True
            elif len(self._pastas_raiz()) > 1:
                # Está em uma raiz específica, mas há 2+ raízes → volta para a virtual
                pode_voltar = True
        
        self.btn_voltar.setEnabled(pode_voltar)
        
        # Tooltip contextual
        if em_busca:
            self.btn_voltar.setToolTip(ui('Voltar para a tela de pesquisa'))
        elif (self.pasta_atual is not None 
            and self._eh_pasta_raiz() 
            and len(self._pastas_raiz()) > 1):
            self.btn_voltar.setToolTip(ui('Voltar para a seleção de pastas raiz'))
        elif (self.pasta_atual is not None 
            and not self._eh_pasta_raiz()):
            self.btn_voltar.setToolTip(ui('Voltar para a pasta anterior'))
        else:
            self.btn_voltar.setToolTip("Você já está na raiz da biblioteca")

    def _indexar_e_carregar(self):
        """Atualiza a biblioteca (botão 'Atualizar' e troca de pasta raiz nas Preferências)."""
        notificar_status(self, "Atualizando biblioteca... 5%", 5)

        raizes = self._pastas_raiz()
        if not raizes:
            notificar_status(self, "Nenhuma pasta raiz configurada", None)
            return

        # 1) Remove do banco tudo que está fora das pastas mapeadas (ex.: pasta raiz anterior)
        try:
            podar_midias_fora_das_raizes(raizes)
        except Exception as e:
            print(f"Erro ao podar o banco: {e}")

        # 2) Re-varre cada raiz DISPONÍVEL (remove arquivos que sumiram e adiciona os novos)
        for raiz in raizes:
            if not os.path.isdir(raiz):
                continue
            try:
                self._sincronizar_pasta(raiz)
            except Exception as e:
                print(f"Erro ao sincronizar {raiz}: {e}")

        # 3) Decide qual pasta mostrar depois da atualização
        if self._eh_raiz_virtual():
            destino = None
        else:
            destino = self.pasta_atual
            if (not destino or not os.path.exists(destino)
                    or not caminho_pertence_a_raizes(destino, raizes)):
                destino = self._pasta_raiz()
        self.pasta_atual = destino
        self._carregar_pasta(self.pasta_atual)

        # 4) Atualiza Dashboard (contadores e sugestões) e Pesquisa
        try:
            self.parent_app.dashboard_interface._atualizar_estatisticas()
        except Exception as e:
            print(f"Erro ao atualizar a Dashboard: {e}")
        try:
            self.parent_app.pesquisa_interface._atualizar_dados_pesquisa()
        except Exception as e:
            print(f"Erro ao atualizar a Pesquisa: {e}")

        notificar_status(self, "Biblioteca atualizada", None)

    def _voltar_pasta(self):
        if getattr(self, "termo_busca", ""):
            self._limpar_busca()
            pesquisa = getattr(self.parent_app, "pesquisa_interface", None)
            if pesquisa:
                try:
                    self.parent_app.switchTo(pesquisa)
                except Exception:
                    pass
            return

        # Se estamos dentro de uma raiz específica, volta para o diretório pai
        if self.pasta_atual and not self._eh_pasta_raiz():
            self.pasta_atual = os.path.dirname(self.pasta_atual)
            # Se o diretório pai é uma raiz e há 2+ raízes, sobe para a raiz virtual
            if self._eh_pasta_raiz() and len(self._pastas_raiz()) > 1:
                self.pasta_atual = None
            self._carregar_pasta(self.pasta_atual)
            return

        # Se estamos em uma raiz específica e há raiz virtual, sobe para ela
        if self.pasta_atual and self._eh_pasta_raiz() and len(self._pastas_raiz()) > 1:
            self.pasta_atual = None
            self._carregar_pasta(None)
            return

        # Já estamos na raiz (virtual ou única) — não faz nada

    def _mostrar_ocultos_agora(self):
        return bool(self.parent_app.mostrar_ocultos_global or self.parent_app.mostrar_ocultos_local)

    def _pastas_ocultas_set(self):
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT caminho FROM pastas_ocultas")
            ocultas = {os.path.normcase(os.path.normpath(r[0])) for r in cursor.fetchall()}
            conn.close()
            return ocultas
        except Exception:
            return set()

    def _tem_subpastas(self, caminho):
        """Verificação rápida (para na primeira subpasta encontrada)."""
        try:
            with os.scandir(caminho) as it:
                for entrada in it:
                    try:
                        if entrada.is_dir():
                            return True
                    except OSError:
                        continue
        except Exception:
            pass
        return False

    def _listar_subpastas(self, caminho):
        """Nomes das subpastas diretas, em ordem alfabética (respeita pastas ocultas)."""
        mostrar = self._mostrar_ocultos_agora()
        ocultas = set() if mostrar else self._pastas_ocultas_set()
        nomes = []
        try:
            with os.scandir(caminho) as it:
                for entrada in it:
                    try:
                        if not entrada.is_dir():
                            continue
                    except OSError:
                        continue
                    if not mostrar and os.path.normcase(os.path.normpath(entrada.path)) in ocultas:
                        continue
                    nomes.append(entrada.name)
        except Exception:
            return []
        return sorted(nomes, key=str.lower)

    def _criar_item_arvore(self, caminho, nome, eh_raiz=False):
        item = QTreeWidgetItem([nome])
        item.setData(0, Qt.ItemDataRole.UserRole, caminho)
        item.setIcon(0, FluentIcon.FOLDER.icon())
        item.setToolTip(0, caminho)
        if eh_raiz:
            fonte = item.font(0)
            fonte.setBold(True)
            item.setFont(0, fonte)
        if self._tem_subpastas(caminho):
            # Item "fantasma": faz a seta de expandir aparecer; é trocado ao expandir
            fantasma = QTreeWidgetItem(["…"])
            fantasma.setData(0, Qt.ItemDataRole.UserRole, None)
            item.addChild(fantasma)
        return item

    def _eh_fantasma(self, item):
        return item.childCount() == 1 and item.child(0).data(0, Qt.ItemDataRole.UserRole) is None

    def _garantir_filhos(self, item):
        """Carrega as subpastas de um item que ainda mostra só o item fantasma."""
        if not self._eh_fantasma(item):
            return
        item.takeChild(0)
        caminho = item.data(0, Qt.ItemDataRole.UserRole)
        for nome in self._listar_subpastas(caminho):
            item.addChild(self._criar_item_arvore(os.path.join(caminho, nome), nome))

    def _atualizar_filhos_item(self, item):
        """Se as subpastas mudaram no disco (criar/renomear/excluir), refaz os filhos do item."""
        if self._eh_fantasma(item):
            return
        caminho = item.data(0, Qt.ItemDataRole.UserRole)
        if not caminho or not os.path.isdir(caminho):
            return
        nomes = self._listar_subpastas(caminho)
        existentes = [item.child(i).text(0) for i in range(item.childCount())]
        if [n.lower() for n in nomes] == [e.lower() for e in existentes]:
            return
        item.takeChildren()
        for nome in nomes:
            item.addChild(self._criar_item_arvore(os.path.join(caminho, nome), nome))

    def _construir_arvore(self):
        self.arvore.clear()
        for raiz in self._pastas_raiz():
            if os.path.isdir(raiz):
                item = self._criar_item_arvore(raiz, os.path.basename(raiz) or raiz, eh_raiz=True)
                self.arvore.addTopLevelItem(item)

    def _ao_expandir_item_arvore(self, item):
        self._garantir_filhos(item)

    def _ao_clicar_item_arvore(self, item, coluna):
        caminho = item.data(0, Qt.ItemDataRole.UserRole)
        if caminho and os.path.isdir(caminho):
            self._entrar_pasta(caminho)

    def _sincronizar_arvore(self, caminho):
        """Deixa a árvore igual à pasta que está aberta: expande o caminho e seleciona a pasta."""
        if not hasattr(self, "arvore"):
            return
        raizes = self._pastas_raiz()
        assinatura = (
            tuple(os.path.normcase(os.path.normpath(r)) for r in raizes),
            self._mostrar_ocultos_agora(),
        )
        if assinatura != self._arvore_assinatura:  # raízes mudaram ou "ocultos" foi ligado/desligado
            self._arvore_assinatura = assinatura
            self._construir_arvore()

        self.arvore.blockSignals(True)
        try:
            if not caminho:  # raiz virtual: nenhuma pasta selecionada
                self.arvore.clearSelection()
                self.arvore.setCurrentItem(None)
                return

            alvo = os.path.normcase(os.path.normpath(caminho))
            for i in range(self.arvore.topLevelItemCount()):
                item = self.arvore.topLevelItem(i)
                raiz = item.data(0, Qt.ItemDataRole.UserRole)
                raiz_norm = os.path.normcase(os.path.normpath(raiz))
                if alvo != raiz_norm and not alvo.startswith(raiz_norm + os.sep):
                    continue

                restante = os.path.relpath(caminho, raiz)
                partes = [] if restante == "." else restante.split(os.sep)
                for parte in partes:
                    self._garantir_filhos(item)
                    item.setExpanded(True)
                    achado = None
                    for j in range(item.childCount()):
                        filho = item.child(j)
                        if filho.text(0).lower() == parte.lower():
                            achado = filho
                            break
                    if achado is None:
                        break
                    item = achado

                self._atualizar_filhos_item(item)
                self.arvore.setCurrentItem(item)
                self.arvore.scrollToItem(item)
                return

            self.arvore.clearSelection()
        finally:
            self.arvore.blockSignals(False)

    def _atualizar_biblioteca(self):
        """Botão 'Atualizar': refaz a árvore e re-sincroniza a biblioteca."""
        self._arvore_assinatura = None
        self._indexar_e_carregar()

    EXT_FOTO_MENU = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}

    def _arquivos_visiveis(self):
        """Arquivos (não pastas) da grade, na ordem em que aparecem."""
        return [c for c in self._caminhos_visiveis_na_grade() if os.path.isfile(c)]

    def _arquivo_alvo(self):
        """O arquivo selecionado (o último clicado, ou o único selecionado) que esteja
        visível na pasta aberta. None se não houver."""
        visiveis = set(self._caminhos_visiveis_na_grade())
        if (self.ultimo_selecionado and self.ultimo_selecionado in self.itens_selecionados
                and self.ultimo_selecionado in visiveis and os.path.isfile(self.ultimo_selecionado)):
            return self.ultimo_selecionado
        arquivos = [c for c in self.itens_selecionados if c in visiveis and os.path.isfile(c)]
        return arquivos[0] if len(arquivos) == 1 else None

    def _atualizar_info_status(self):
        """Mostra na barra de status as informações do arquivo selecionado (sem zoom)."""
        app = self.parent_app
        if app is None or not hasattr(app, "mostrar_info_arquivo"):
            return
        alvo = self._arquivo_alvo()
        if alvo is None:
            app.limpar_info_arquivo()
            return
        arquivos = self._arquivos_visiveis()
        posicao = arquivos.index(alvo) + 1 if alvo in arquivos else None
        app.mostrar_info_arquivo(alvo, posicao, len(arquivos))

    def _arquivo_alvo_ou_aviso(self):
        alvo = self._arquivo_alvo()
        if alvo is None:
            InfoBar.warning(
                title="Nenhum arquivo selecionado",
                content="Clique em um arquivo da pasta e tente de novo.",
                parent=self, duration=2200
            )
        return alvo

    def _selecionar_arquivo(self, caminho):
        self.itens_selecionados = {caminho}
        self.ultimo_selecionado = caminho
        self._atualizar_visual_selecao()
        for i in range(self.flow_layout.count()):
            item = self.flow_layout.itemAt(i)
            w = item.widget() if item else None
            if w is not None and getattr(w, "_caminho_item", None) == caminho:
                self.scroll_area.ensureWidgetVisible(w, 20, 20)
                break

    def _navegar_arquivo(self, destino):
        """destino: 'proximo', 'anterior', 'primeiro' ou 'ultimo'."""
        arquivos = self._arquivos_visiveis()
        if not arquivos:
            InfoBar.info(title="Sem arquivos", content="Não há arquivos nesta pasta.", parent=self, duration=1800)
            return
        atual = self._arquivo_alvo()
        idx_atual = arquivos.index(atual) if atual in arquivos else None
        if destino == "primeiro":
            idx = 0
        elif destino == "ultimo":
            idx = len(arquivos) - 1
        elif destino == "proximo":
            idx = 0 if idx_atual is None else min(idx_atual + 1, len(arquivos) - 1)
        else:  # anterior
            idx = len(arquivos) - 1 if idx_atual is None else max(idx_atual - 1, 0)
        self._selecionar_arquivo(arquivos[idx])

    def _ir_para_arquivo(self):
        arquivos = self._arquivos_visiveis()
        if not arquivos:
            InfoBar.info(title="Sem arquivos", content="Não há arquivos nesta pasta.", parent=self, duration=1800)
            return
        atual = self._arquivo_alvo()
        posicao = arquivos.index(atual) + 1 if atual in arquivos else 1
        numero, ok = QInputDialog.getInt(
            self, "Ir para…", f"Número do arquivo (1 a {len(arquivos)}):",
            posicao, 1, len(arquivos)
        )
        if ok:
            self._selecionar_arquivo(arquivos[numero - 1])

    def _acao_abrir_com(self):
        caminho = self._arquivo_alvo_ou_aviso()
        if not caminho:
            return
        try:
            # Janela do Windows "Como você deseja abrir este arquivo?"
            subprocess.Popen(["rundll32.exe", "shell32.dll,OpenAs_RunDLL", caminho])
        except Exception as e:
            InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=3000)

    def _acao_imprimir(self):
        caminho = self._arquivo_alvo_ou_aviso()
        if not caminho:
            return
        if os.path.splitext(caminho)[1].lower() not in self.EXT_FOTO_MENU:
            InfoBar.warning(
                title="Imprimir", content="A impressão está disponível apenas para imagens.",
                parent=self, duration=2500
            )
            return
        try:
            os.startfile(caminho, "print")  # assistente "Imprimir Imagens" do Windows
        except Exception as e:
            InfoBar.error(title="Erro ao imprimir", content=str(e), parent=self, duration=3000)

    def _acao_abrir_local(self):
        caminho = self._arquivo_alvo_ou_aviso()
        if not caminho:
            return
        try:
            subprocess.Popen(f'explorer /select,"{os.path.normpath(caminho)}"')
        except Exception as e:
            InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=3000)

    def _acao_renomear(self):
        caminho = self._arquivo_alvo_ou_aviso()
        if caminho:
            self._renomear_item(caminho)

    def _acao_tags(self):
        caminho = self._arquivo_alvo_ou_aviso()
        if caminho:
            self._editar_tags(caminho)

    def _acao_propriedades(self):
        caminho = self._arquivo_alvo_ou_aviso()
        if not caminho:
            return
        if not abrir_propriedades_windows(caminho):
            InfoBar.error(
                title=ui('Propriedades'), content="Não foi possível abrir as propriedades do Windows.",
                parent=self, duration=3000
            )

    def _alternar_ocultos_pelo_menu(self):
        self._toggle_ocultos_local(not self.parent_app.mostrar_ocultos_local)

    def _abrir_menu_principal(self):
        """Menu ☰ da Biblioteca (Arquivo, Navegação, Ocultos)."""
        from PyQt6.QtCore import QPoint
        from qfluentwidgets import RoundMenu, Action, MenuAnimationType

        alvo = self._arquivo_alvo()
        tem_arquivo = alvo is not None
        eh_imagem = tem_arquivo and os.path.splitext(alvo)[1].lower() in self.EXT_FOTO_MENU
        tem_arquivos_na_pasta = bool(self._arquivos_visiveis())

        def adicionar(menu_destino, icone, texto, slot, atalho=None, habilitado=True):
            acao = Action(icone, ui(texto), menu_destino)
            if atalho:
                acao.setShortcut(QKeySequence(atalho))
            acao.setEnabled(habilitado)
            acao.triggered.connect(lambda checked=False, s=slot: s())
            menu_destino.addAction(acao)
            return acao

        menu = RoundMenu(parent=self)

        # ---- Arquivo ----
        sub_arquivo = RoundMenu(ui("Arquivo"), self)
        sub_arquivo.setIcon(FluentIcon.DOCUMENT)
        adicionar(sub_arquivo, FluentIcon.APPLICATION, "Abrir com…", self._acao_abrir_com, "D", tem_arquivo)
        adicionar(sub_arquivo, FluentIcon.PRINT, "Imprimir…", self._acao_imprimir, "Ctrl+P", eh_imagem)
        sub_arquivo.addSeparator()
        adicionar(sub_arquivo, FluentIcon.FOLDER, "Abrir local do arquivo…", self._acao_abrir_local, "L", tem_arquivo)
        sub_arquivo.addSeparator()
        adicionar(sub_arquivo, FluentIcon.EDIT, "Renomear…", self._acao_renomear, "F2", tem_arquivo)
        adicionar(sub_arquivo, FluentIcon.TAG, "TAGs…", self._acao_tags, None, tem_arquivo)
        sub_arquivo.addSeparator()
        adicionar(sub_arquivo, FluentIcon.INFO, "Propriedades do arquivo", self._acao_propriedades, "Alt+Return", tem_arquivo)
        menu.addMenu(sub_arquivo)

        # ---- Navegação ----
        sub_nav = RoundMenu(ui("Navegação"), self)
        sub_nav.setIcon(FluentIcon.RIGHT_ARROW)
        adicionar(sub_nav, FluentIcon.RIGHT_ARROW, "Ver próximo arquivo", lambda: self._navegar_arquivo("proximo"), "Right", tem_arquivos_na_pasta)
        adicionar(sub_nav, FluentIcon.LEFT_ARROW, "Ver arquivo anterior", lambda: self._navegar_arquivo("anterior"), "Left", tem_arquivos_na_pasta)
        sub_nav.addSeparator()
        adicionar(sub_nav, FluentIcon.SEARCH, "Ir para…", self._ir_para_arquivo, "Ctrl+G", tem_arquivos_na_pasta)
        adicionar(sub_nav, FluentIcon.CARE_LEFT_SOLID, "Ir para o primeiro arquivo", lambda: self._navegar_arquivo("primeiro"), "Home", tem_arquivos_na_pasta)
        adicionar(sub_nav, FluentIcon.CARE_RIGHT_SOLID, "Ir para o último arquivo", lambda: self._navegar_arquivo("ultimo"), "End", tem_arquivos_na_pasta)
        menu.addMenu(sub_nav)

        menu.addSeparator()

        # ---- Ocultos (liga/desliga na pasta que está sendo vista) ----
        ocultos_ligado = bool(self.parent_app.mostrar_ocultos_local)
        adicionar(
            menu,
            FluentIcon.VIEW if ocultos_ligado else FluentIcon.HIDE,
            "Ocultos: ligado" if ocultos_ligado else "Ocultos: desligado",
            self._alternar_ocultos_pelo_menu
        )

        posicao = self.btn_menu.mapToGlobal(QPoint(self.btn_menu.width() - 230, self.btn_menu.height() + 4))
        menu.exec(posicao, aniType=MenuAnimationType.DROP_DOWN)

    def _toggle_ocultos_local(self, ativo):
        self.parent_app.mostrar_ocultos_local = ativo
        self._carregar_pasta(self.pasta_atual)

    def aplicar_busca(self, termo):
        self.termo_busca = termo.lower().strip()
        if not self.termo_busca:
            self.lbl_filtro_ativo.setText("")
            self.btn_limpar_busca.setVisible(False)
            self._carregar_pasta(self.pasta_atual)
            return
        self.lbl_filtro_ativo.setText(f'🔍 Resultados para "{termo}"')
        self.btn_limpar_busca.setVisible(True)
        self._carregar_pasta(self.pasta_atual)

    def _criar_nova_pasta(self):
        nome, ok = pedir_nome_pasta(self)
        if ok and nome.strip():
            try:
                nova_pasta = os.path.join(self.pasta_atual, nome.strip())
                os.makedirs(nova_pasta, exist_ok=True)
                InfoBar.success(
                    title=ui('Sucesso'), content=f"Pasta '{nome.strip()}' criada.",
                    parent=self, duration=2000
                )
                self._carregar_pasta(self.pasta_atual)
            except Exception as e:
                InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=3000)

    def _carregar_pasta(self, caminho):
        """Carrega o conteúdo da pasta atual. Se caminho=None, mostra a raiz virtual."""
        self.pasta_atual = caminho
        self._atualizar_estado_botao_voltar()
        try:
            self._sincronizar_arvore(caminho)
        except Exception as e:
            print(f"[Biblioteca] erro ao sincronizar a árvore de pastas: {e}")
        # Recarregar recria os cards: limpa a seleção e a informação da barra de status
        self.itens_selecionados.clear()
        self.ultimo_selecionado = None
        self._atualizar_info_status()
        termo = getattr(self, "termo_busca", "")

        # Limpa cards atuais
        while self.flow_layout.count():
            item = self.flow_layout.takeAt(0)
            if item is None:
                continue
            w = item.widget() if hasattr(item, "widget") else item
            if isinstance(w, QWidget):
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self.workers_thumbs.clear()

        # RAIZ VIRTUAL: mostra as 2 raízes como cards
        if caminho is None and len(self._pastas_raiz()) > 1:
            self.lbl_caminho.setText(ui('Biblioteca'))
            for raiz in self._pastas_raiz():
                if os.path.isdir(raiz):
                    self._criar_card_pasta({
                        "nome": os.path.basename(raiz) or raiz,
                        "caminho": raiz,
                        "oculta": False,
                        "eh_raiz_virtual_item": True,
                    })
            return

        # Pasta normal
        if not termo:
            self.lbl_caminho.setText(f"Biblioteca / {os.path.basename(caminho) or caminho}")
            self._sincronizar_pasta(caminho)

            try:
                itens_dir = os.listdir(caminho)
            except Exception:
                itens_dir = []

            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT caminho FROM pastas_ocultas")
            pastas_ocultas = [row[0] for row in cursor.fetchall()]
            conn.close()

            pastas = []
            for item in itens_dir:
                caminho_completo = os.path.join(caminho, item)
                if os.path.isdir(caminho_completo):
                    is_oculta = caminho_completo in pastas_ocultas
                    if not is_oculta or self.parent_app.mostrar_ocultos_global or self.parent_app.mostrar_ocultos_local:
                        pastas.append({"nome": item, "caminho": caminho_completo, "oculta": is_oculta})
            pastas.sort(key=lambda x: x["nome"].lower())
            for pasta in pastas:
                self._criar_card_pasta(pasta)
        else:
            self.lbl_caminho.setText(f'Biblioteca / 🔍 Resultados para "{termo}"')
            # Busca em TODAS as raízes
            pastas_encontradas = []
            try:
                conn = conectar_db()
                cursor = conn.cursor()
                cursor.execute("SELECT caminho FROM pastas_ocultas")
                set_ocultas = {r[0] for r in cursor.fetchall()}
                conn.close()

                for raiz in self._pastas_raiz():
                    for raiz_dir, subdirs, _ in os.walk(raiz):
                        for subdir in subdirs:
                            caminho_pasta = os.path.join(raiz_dir, subdir)
                            is_oculta = caminho_pasta in set_ocultas
                            if is_oculta and not self.parent_app.mostrar_ocultos_global and not self.parent_app.mostrar_ocultos_local:
                                continue
                            if termo.lower() in subdir.lower():
                                pastas_encontradas.append({
                                    "nome": subdir,
                                    "caminho": caminho_pasta,
                                    "oculta": is_oculta
                                })
            except Exception as e:
                print(f"Erro ao buscar pastas: {e}")

            pastas_encontradas.sort(key=lambda x: x["nome"].lower())
            for pasta in pastas_encontradas:
                self._criar_card_pasta(pasta)

        # Consulta arquivos no banco (em TODAS as raízes, filtrando pela pasta atual)
        query = "SELECT caminho, nome, tipo, oculto FROM midias WHERE tipo != 'pasta'"
        params = []
        if not self.parent_app.mostrar_ocultos_global and not self.parent_app.mostrar_ocultos_local:
            query += " AND oculto = 0"
        if self.filtro_tipo != "tudo":
            query += " AND tipo = ?"
            params.append(self.filtro_tipo)
        if termo:
            query += " AND (nome LIKE ? OR tags LIKE ?)"
            params.extend([f"%{termo}%", f"%{termo}%"])

        pesquisa_ui = getattr(self.parent_app, "pesquisa_interface", None)
        data_inicio = getattr(pesquisa_ui, "data_inicio", None)
        data_fim = getattr(pesquisa_ui, "data_fim", None)
        if data_inicio:
            query += " AND data_adicionado != '' AND data_adicionado >= ?"
            params.append(data_inicio)
        if data_fim:
            query += " AND data_adicionado != '' AND data_adicionado <= ?"
            params.append(data_fim)

        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute(query, tuple(params))
        arquivos = cursor.fetchall()
        conn.close()

        caminho_norm = os.path.normpath(caminho).lower() if caminho else ""
        for caminho_arq, nome, tipo, oculto in arquivos:
            if os.path.isdir(caminho_arq):
                continue
            if termo:
                self._criar_card_arquivo(caminho_arq, nome, tipo, oculto)
            else:
                dir_arquivo = os.path.dirname(os.path.normpath(caminho_arq)).lower()
                if dir_arquivo == caminho_norm:
                    self._criar_card_arquivo(caminho_arq, nome, tipo, oculto)

    def _criar_card_pasta(self, dados):
        card = CardWidget(self)
        card.setFixedSize(160, 160)
        card.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(card)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(5)

        icone = IconWidget(FluentIcon.FOLDER, card)
        icone.setFixedSize(48, 48)
        if dados["oculta"]:
            icone.setStyleSheet(estilo_tema("color: #94a3b8;"))
        layout.addWidget(icone, alignment=Qt.AlignmentFlag.AlignCenter)

        nome_label = BodyLabel(dados["nome"], card)
        nome_label.setWordWrap(True)
        nome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nome_label.setFixedWidth(140)
        if len(dados["nome"]) > 20:
            nome_label.setText(dados["nome"][:17] + "...")
        if dados["oculta"]:
            nome_label.setStyleSheet(estilo_tema("color: #94a3b8;"))
        layout.addWidget(nome_label)

        card._caminho_item = dados["caminho"]
        caminho_pasta = dados["caminho"]

        class _ClickRelay(QObject):
            def __init__(self, card_ref, click_fn, dblclick_fn):
                super().__init__(card_ref)
                self.card = card_ref
                self.click = click_fn
                self.dblclick = dblclick_fn

            def eventFilter(self, obj, event):
                if event.type() == event.Type.MouseButtonPress:
                    self.click(event)
                    return False
                elif event.type() == event.Type.MouseButtonDblClick:
                    self.dblclick()
                    return True
                return False

        relay = _ClickRelay(
            card,
            lambda e, c=caminho_pasta: self._mouse_press_event_card(e, c),
            lambda c=caminho_pasta: self._entrar_pasta(c)
        )
        for child in card.findChildren(QWidget):
            child.installEventFilter(relay)
        card._click_relay = relay

        card.mouseDoubleClickEvent = lambda e, c=caminho_pasta: self._entrar_pasta(c)
        card.contextMenuEvent = lambda e, d=dados: self._menu_pasta(e, d)

        self.flow_layout.addWidget(card)

    def _criar_card_arquivo(self, caminho, nome, tipo, oculto):
            card = CardWidget(self)
            card.setFixedSize(160, 180)
            layout = QVBoxLayout(card)
            layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.setSpacing(5)

            thumb_label = QLabel(card)
            thumb_label.setFixedSize(140, 100)
            thumb_label.setStyleSheet(estilo_tema("background-color: #334155; border-radius: 4px; color: #94a3b8; font-size: 24px;"))
            thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            if oculto:
                thumb_label.setStyleSheet(estilo_tema("background-color: #1e293b; border-radius: 4px; color: #64748b; font-size: 24px;"))

            if tipo == "video":
                thumb_label.setText("🎬")
            elif tipo == "foto":
                thumb_label.setText("📸")
            else:
                thumb_label.setText("🎵")
            layout.addWidget(thumb_label)

            nome_label = BodyLabel(nome, card)
            nome_label.setWordWrap(True)
            nome_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            nome_label.setFixedWidth(140)
            if len(nome) > 20:
                nome_label.setText(nome[:17] + "...")
            if oculto:
                nome_label.setStyleSheet(estilo_tema("color: #94a3b8;"))
            layout.addWidget(nome_label)

            card._caminho_item = caminho

            class _ClickRelay(QObject):
                def __init__(self, card_ref, click_fn):
                    super().__init__(card_ref)
                    self.card = card_ref
                    self.click = click_fn

                def eventFilter(self, obj, event):
                    if event.type() == event.Type.MouseButtonPress:
                        self.click(event)
                        return True
                    elif event.type() == event.Type.MouseButtonDblClick:
                        self.card.mouseDoubleClickEvent(event)
                        return True
                    return False

            relay = _ClickRelay(card, lambda e, c=caminho: self._mouse_press_event_card(e, c))
            for child in card.findChildren(QWidget):
                child.installEventFilter(relay)
            card._click_relay = relay

            card.mousePressEvent = lambda e, c=caminho: self._mouse_press_event_card(e, c)
            card.mouseDoubleClickEvent = lambda e, c=caminho: self._abrir_arquivo(c)
            card.contextMenuEvent = lambda e, c=caminho, o=oculto: self._menu_arquivo(e, c, o)
            self.flow_layout.addWidget(card)

            if not oculto:
                worker = ThumbWorker(caminho, tipo, self)
                worker.thumb_pronta.connect(
                    lambda caminho_ref, pixmap, lbl=thumb_label: self._aplicar_thumb(lbl, caminho_ref, pixmap)
                )
                self.workers_thumbs.append(worker)
                worker.start()

    def _aplicar_thumb(self, lbl, caminho, pixmap):
        if pixmap.isNull() or lbl is None:
            return
        try:
            if not lbl.parent():
                return
            scaled = pixmap.scaled(
                140, 100, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            lbl.setPixmap(scaled)
        except RuntimeError:
            # O QLabel já foi deletado enquanto a thread de thumbnail rodava
            pass

    def _entrar_pasta(self, caminho):
        if getattr(self, "termo_busca", ""):
            self.termo_busca = ""
            self.lbl_filtro_ativo.setText("")
            self.btn_limpar_busca.setVisible(False)
            try:
                self.parent_app.entry_busca.clear()
                self.parent_app.entry_busca.setVisible(False)
            except Exception:
                pass
        self.pasta_atual = caminho
        self._carregar_pasta(caminho)

    def _abrir_arquivo(self, caminho):
        """Abre arquivo no visualizador interno (foto/vídeo) ou no sistema (outros)."""
        if not os.path.exists(caminho):
            InfoBar.error(title=ui('Erro'), content="Arquivo não encontrado.", parent=self, duration=2000)
            return
        
        ext = os.path.splitext(caminho)[1].lower()
        ext_foto = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
        ext_video = {".mp4", ".mkv", ".avi", ".mov", ".webm"}
        
        # Abre no visualizador interno se for foto ou vídeo
        if ext in ext_foto or ext in ext_video:
            tipo = "foto" if ext in ext_foto else "video"
            pasta_origem = os.path.dirname(caminho)
            
            # Verifica se o visualizador está disponível
            viewer = getattr(self.parent_app, "media_viewer_interface", None)
            if viewer:
                viewer.abrir_midia(caminho, tipo, pasta_origem)
            else:
                # Fallback: abre no sistema
                os.startfile(caminho)
        else:
            # Outros tipos: abre no sistema
            os.startfile(caminho)
            
    def _mouse_press_event_card(self, event, caminho):
        self._toggle_selecao(caminho, event)
        event.ignore()
        
    def _aplicar_busca_estilo_v27(self, texto_busca: str):
        """Filtra os cards visíveis no flow_layout pelo termo digitado, preservando filtros existentes."""
        termo = (texto_busca or "").lower().strip()
        for i in range(self.flow_layout.count()):
            item = self.flow_layout.takeAt(0)
            if item is None:
                continue
            w = item.widget() if hasattr(item, "widget") else item
            if not isinstance(w, QWidget):
                continue

            self.flow_layout.addWidget(w)
            caminho_item = getattr(w, "_caminho_item", "")
            nome_base = os.path.basename(caminho_item).lower()
            if not termo or termo in nome_base:
                w.show()
            else:
                w.hide()

    # --------------------------------------------------------------------------
    # Menus de Contexto da Biblioteca
    # --------------------------------------------------------------------------
    def _menu_pasta(self, event, dados):
        caminho = dados["caminho"]
        if len(self.itens_selecionados) > 1 and caminho in self.itens_selecionados:
            return self._menu_lote(event)

        eh_raiz = self._eh_pasta_raiz(caminho)
        menu = QMenu(self)
        menu.setStyleSheet(estilo_tema("background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;"))

        act_abrir = QAction(ui('▶ Abrir Pasta'),  self)
        act_abrir.triggered.connect(lambda: os.startfile(caminho))
        menu.addAction(act_abrir)

        act_entrar = QAction(ui('📂 Explorar'),  self)
        act_entrar.triggered.connect(lambda: self._entrar_pasta(caminho))
        menu.addAction(act_entrar)

        menu.addSeparator()

        act_copiar = QAction(ui('📋 Copiar'),  self)
        act_copiar.triggered.connect(lambda: self._clipboard_copiar("pasta", caminho))
        menu.addAction(act_copiar)

        act_recortar = QAction(ui('✂️ Recortar'),  self)
        act_recortar.triggered.connect(lambda: self._clipboard_recortar("pasta", caminho))
        menu.addAction(act_recortar)

        menu.addSeparator()

        if not eh_raiz:
            act_renomear = QAction(ui('✏️ Renomear'),  self)
            act_renomear.triggered.connect(lambda: self._renomear_item(caminho))
            menu.addAction(act_renomear)
        else:
            act_renomear_bloq = QAction(ui('✏️ Renomear (bloqueado)'),  self)
            act_renomear_bloq.setEnabled(False)
            menu.addAction(act_renomear_bloq)

        act_tags = QAction(ui('🏷️ Tags'),  self)
        act_tags.triggered.connect(lambda: self._editar_tags(caminho))
        menu.addAction(act_tags)

        menu.addSeparator()

        if dados["oculta"]:
            act_revelar = QAction(ui('👁️ Revelar Pasta'),  self)
            act_revelar.triggered.connect(lambda: self._revelar_pasta(caminho))
            menu.addAction(act_revelar)
        else:
            act_ocultar = QAction(ui('🙈 Ocultar Pasta'),  self)
            act_ocultar.triggered.connect(lambda: self._ocultar_pasta(caminho))
            menu.addAction(act_ocultar)

        act_propriedades = QAction(ui('ℹ️ Propriedades'),  self)
        act_propriedades.triggered.connect(lambda: self._abrir_propriedades(caminho))
        menu.addAction(act_propriedades)

        menu.addSeparator()

        if not eh_raiz:
            act_excluir = QAction(ui('🗑️ Excluir'),  self)
            act_excluir.triggered.connect(lambda: self._excluir_item_com_confirmacao(caminho, "pasta"))
            menu.addAction(act_excluir)
        else:
            act_excluir_bloq = QAction(ui('🗑️ Excluir (bloqueado)'),  self)
            act_excluir_bloq.setEnabled(False)
            menu.addAction(act_excluir_bloq)

        menu.exec(event.globalPos())

    def _menu_arquivo(self, event, caminho, oculto):
        if len(self.itens_selecionados) > 1 and caminho in self.itens_selecionados:
            return self._menu_lote(event)

        menu = QMenu(self)
        menu.setStyleSheet(estilo_tema("background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;"))

        act_abrir = QAction(ui('▶ Abrir Mídia'),  self)
        act_abrir.triggered.connect(lambda: self._abrir_arquivo(caminho))
        menu.addAction(act_abrir)

        act_pasta = QAction(ui('📂 Abrir Pasta do Arquivo'),  self)
        act_pasta.triggered.connect(lambda: os.startfile(os.path.dirname(caminho)))
        menu.addAction(act_pasta)

        menu.addSeparator()

        act_copiar = QAction(ui('📋 Copiar'),  self)
        act_copiar.triggered.connect(lambda: self._clipboard_copiar("arquivo", caminho))
        menu.addAction(act_copiar)

        act_recortar = QAction(ui('✂️ Recortar'),  self)
        act_recortar.triggered.connect(lambda: self._clipboard_recortar("arquivo", caminho))
        menu.addAction(act_recortar)

        menu.addSeparator()

        act_renomear = QAction(ui('✏️ Renomear'),  self)
        act_renomear.triggered.connect(lambda: self._renomear_item(caminho))
        menu.addAction(act_renomear)

        act_tags = QAction(ui('🏷️ Tags'),  self)
        act_tags.triggered.connect(lambda: self._editar_tags(caminho))
        menu.addAction(act_tags)

        menu.addSeparator()

        if oculto:
            act_revelar = QAction(ui('👁️ Revelar'),  self)
            act_revelar.triggered.connect(lambda: self._revelar_arquivo(caminho))
            menu.addAction(act_revelar)
        else:
            act_ocultar = QAction(ui('🙈 Ocultar'),  self)
            act_ocultar.triggered.connect(lambda: self._ocultar_arquivo(caminho))
            menu.addAction(act_ocultar)

        act_propriedades = QAction(ui('ℹ️ Propriedades'),  self)
        act_propriedades.triggered.connect(lambda: self._abrir_propriedades(caminho))
        menu.addAction(act_propriedades)

        menu.addSeparator()

        act_excluir = QAction(ui('🗑️ Excluir'),  self)
        act_excluir.triggered.connect(lambda: self._excluir_item_com_confirmacao(caminho, "arquivo"))
        menu.addAction(act_excluir)

        menu.exec(event.globalPos())

    def _menu_lote(self, event):
        menu = QMenu(self)
        menu.setStyleSheet(estilo_tema("background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;"))
        n = len(self.itens_selecionados)
        menu.addAction(QAction(f"📋 Copiar {n} itens", self, triggered=self._lote_copiar))
        menu.addAction(QAction(f"✂️ Recortar {n} itens", self, triggered=self._lote_recortar))
        menu.addAction(QAction(f"🏷️ Editar tags de {n} itens", self, triggered=self._lote_editar_tags))
        menu.addSeparator()
        menu.addAction(QAction(f"🗑️ Excluir {n} itens", self, triggered=self._lote_excluir))
        menu.exec(event.globalPos())

    def contextMenuEvent(self, event):
        widget_clicado = self.childAt(event.pos())
        if widget_clicado is not None and isinstance(widget_clicado, (CardWidget, QLabel)):
            super().contextMenuEvent(event)
            return

        menu = QMenu(self)
        menu.setStyleSheet(estilo_tema("background-color: #1e293b; color: #f8fafc; border: 1px solid #334155;"))

        clip = getattr(self.parent_app, "clipboard_item", None)
        if clip:
            modo_txt = "Copiado" if clip.get("modo") == "copy" else "Recortado"
            if clip.get("tipo") == "lote":
                qtd = len(clip.get("caminhos", []))
                tipo_txt = f"{qtd} itens"
            else:
                tipo_txt = "pasta" if clip.get("tipo") == "pasta" else "arquivo"
            act_colar = QAction(f"📌 Colar {tipo_txt} ({modo_txt})", self)
            act_colar.triggered.connect(self._clipboard_colar)
            menu.addAction(act_colar)
            menu.addSeparator()

        act_nova_pasta = QAction(ui('📁 Nova Pasta aqui'),  self)
        act_nova_pasta.triggered.connect(self._criar_nova_pasta)
        menu.addAction(act_nova_pasta)

        act_atualizar = QAction(ui('🔄 Atualizar'),  self)
        act_atualizar.triggered.connect(self._indexar_e_carregar)
        menu.addAction(act_atualizar)

        menu.addSeparator()

        act_prop_pasta = QAction(ui('ℹ️ Propriedades da pasta atual'),  self)
        act_prop_pasta.triggered.connect(lambda: self._abrir_propriedades(self.pasta_atual))
        menu.addAction(act_prop_pasta)

        act_tags_pasta = QAction(ui('🏷️ Tags da pasta atual'),  self)
        act_tags_pasta.triggered.connect(lambda: self._editar_tags(self.pasta_atual))
        menu.addAction(act_tags_pasta)

        menu.addSeparator()

        if not self._eh_pasta_raiz():
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM pastas_ocultas WHERE caminho = ?", (self.pasta_atual,))
            oculta = cursor.fetchone() is not None
            conn.close()
            if oculta:
                act_revelar = QAction(ui('👁️ Revelar esta pasta'),  self)
                act_revelar.triggered.connect(lambda: self._revelar_pasta(self.pasta_atual))
                menu.addAction(act_revelar)
            else:
                act_ocultar = QAction(ui('🙈 Ocultar esta pasta'),  self)
                act_ocultar.triggered.connect(lambda: self._ocultar_pasta(self.pasta_atual))
                menu.addAction(act_ocultar)

        menu.exec(event.globalPos())

    # --------------------------------------------------------------------------
    # Operações em Lote e Clipboard Interno (Copiar / Recortar / Colar)
    # --------------------------------------------------------------------------
    def _lote_copiar(self):
        self.parent_app.clipboard_item = {
            "tipo": "lote",
            "caminhos": list(self.itens_selecionados),
            "modo": "copy"
        }
        InfoBar.success(
            title="Copiado",
            content=f"{len(self.itens_selecionados)} itens copiados.",
            parent=self, duration=1500
        )
        self.limpar_selecao()

    def _lote_recortar(self):
        self.parent_app.clipboard_item = {
            "tipo": "lote",
            "caminhos": list(self.itens_selecionados),
            "modo": "cut"
        }
        InfoBar.success(
            title="Recortado",
            content=f"{len(self.itens_selecionados)} itens recortados.",
            parent=self, duration=1500
        )
        self.limpar_selecao()

    def _lote_editar_tags(self):
        dialog = EditarTagsLoteDialog(list(self.itens_selecionados), self.parent_app, self)
        if dialog.exec():
            dialog.salvar()
            self._carregar_pasta(self.pasta_atual)
            self.limpar_selecao()

    def _lote_excluir(self):
        confirm = MessageBox(
            title="Confirmar exclusão em lote",
            content=f"Tem certeza que deseja excluir {len(self.itens_selecionados)} itens?\n\n"
                    "Eles irão para a Lixeira e poderão ser restaurados.",
            parent=self
        )
        if confirm.exec():
            for caminho in list(self.itens_selecionados):
                if not self._eh_pasta_raiz(caminho):
                    self._mover_para_lixeira(caminho)
            self.limpar_selecao()
            self._carregar_pasta(self.pasta_atual)


    # --------------------------------------------------------------------------
    # Ações Individuais (Renomear, Tags, Propriedades, Ocultar, Lixeira)
    # --------------------------------------------------------------------------
    def _renomear_item(self, caminho):
        dialog = RenomearDialog(caminho, self)
        if dialog.exec() and dialog.validar():
            eh_pasta = os.path.isdir(caminho)
            novo_caminho = dialog.novo_caminho
            novo_nome = os.path.basename(novo_caminho)
            try:
                os.rename(caminho, novo_caminho)

                conn = conectar_db()
                cursor = conn.cursor()
                if eh_pasta:
                    cursor.execute(
                        "SELECT caminho FROM midias WHERE caminho LIKE ?",
                        (caminho + os.sep + "%",)
                    )
                    for (filho,) in cursor.fetchall():
                        novo_filho = novo_caminho + filho[len(caminho):]
                        cursor.execute("UPDATE midias SET caminho = ? WHERE caminho = ?", (novo_filho, filho))

                nome_sem_ext = novo_nome if eh_pasta else os.path.splitext(novo_nome)[0]
                cursor.execute(
                    "UPDATE midias SET caminho = ?, nome = ? WHERE caminho = ?",
                    (novo_caminho, nome_sem_ext, caminho)
                )
                cursor.execute(
                    "UPDATE pastas_ocultas SET caminho = ? WHERE caminho = ?",
                    (novo_caminho, caminho)
                )
                conn.commit()
                conn.close()

                InfoBar.success(
                    title="Renomeado",
                    content=f"'{os.path.basename(caminho)}' → '{novo_nome}'",
                    parent=self, duration=2000
                )
                self._carregar_pasta(self.pasta_atual)
            except Exception as e:
                InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=2500)

    def _editar_tags(self, caminho):
        dialog = EditarTagsDialog(caminho, self.parent_app, self)
        if dialog.exec():
            novas_tags = dialog.entry_tags.text().strip()
            try:
                conn = conectar_db()
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM midias WHERE caminho = ?", (caminho,))
                if not cursor.fetchone():
                    nome = os.path.splitext(os.path.basename(caminho))[0]
                    tipo = "pasta" if os.path.isdir(caminho) else "video"
                    tamanho = os.path.getsize(caminho) if os.path.isfile(caminho) else 0
                    cursor.execute(
                        "INSERT INTO midias (caminho, nome, tipo, tamanho, tags) VALUES (?, ?, ?, ?, ?)",
                        (caminho, nome, tipo, tamanho, novas_tags)
                    )
                else:
                    cursor.execute("UPDATE midias SET tags = ? WHERE caminho = ?", (novas_tags, caminho))
                conn.commit()
                conn.close()
                InfoBar.success(title="Tags atualizadas", content="Salvo com sucesso.", parent=self, duration=1500)
            except Exception as e:
                InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=2000)

    def _abrir_propriedades(self, caminho):
        dialog = PropriedadesDialog(caminho, self.parent_app, self)
        if dialog.exec() and dialog.salvar():
            InfoBar.success(
                title="Propriedades salvas",
                content="As alterações foram aplicadas com sucesso.",
                parent=self, duration=1500
            )
            self._carregar_pasta(self.pasta_atual)

    def _excluir_item_com_confirmacao(self, caminho, tipo_item):
        nome = os.path.basename(caminho)
        confirm = MessageBox(
            title="Confirmar exclusão",
            content=f"Mover '{nome}' para a Lixeira?\n\nO item poderá ser restaurado até o aplicativo ser encerrado.",
            parent=self
        )
        if confirm.exec():
            self._mover_para_lixeira(caminho)
            self._carregar_pasta(self.pasta_atual)
            InfoBar.success(
                title="Movido para Lixeira",
                content="O item pode ser restaurado na tela Lixeira.",
                parent=self, duration=2000
            )

    def _ocultar_pasta(self, caminho):
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO pastas_ocultas (caminho) VALUES (?)", (caminho,))
        conn.commit()
        conn.close()
        self._carregar_pasta(self.pasta_atual)

    def _revelar_pasta(self, caminho):
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM pastas_ocultas WHERE caminho = ?", (caminho,))
        conn.commit()
        conn.close()
        self._carregar_pasta(self.pasta_atual)

    def _ocultar_arquivo(self, caminho):
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE midias SET oculto = 1 WHERE caminho = ?", (caminho,))
        conn.commit()
        conn.close()
        self._carregar_pasta(self.pasta_atual)

    def _revelar_arquivo(self, caminho):
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE midias SET oculto = 0 WHERE caminho = ?", (caminho,))
        conn.commit()
        conn.close()
        self._carregar_pasta(self.pasta_atual)

    def _mover_para_lixeira(self, caminho):
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT nome, tipo, tamanho, tags, favorito FROM midias WHERE caminho = ?",
                (caminho,)
            )
            row = cursor.fetchone()
            if not row:
                nome = os.path.basename(caminho)
                tipo = "pasta" if os.path.isdir(caminho) else "arquivo"
                tamanho = 0
                tags, favorito = "", 0
            else:
                nome, tipo, tamanho, tags, favorito = row
            conn.close()

            pasta_lixeira = os.path.join(pasta_aplicativo(), "Temp", "Lixeira")
            os.makedirs(pasta_lixeira, exist_ok=True)
            nome_base = os.path.basename(caminho)
            destino = os.path.join(pasta_lixeira, f"{int(time.time())}_{nome_base}")
            i = 1
            while os.path.exists(destino):
                destino = os.path.join(pasta_lixeira, f"{int(time.time())}_{i}_{nome_base}")
                i += 1
            shutil.move(caminho, destino)

            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO lixeira (caminho_original, nome, tipo, tamanho, tags, favorito, data_exclusao, caminho_temp) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (caminho, nome, tipo, tamanho, tags or "", favorito or 0,
                 datetime.now().strftime("%Y-%m-%d %H:%M:%S"), destino)
            )
            cursor.execute("DELETE FROM midias WHERE caminho = ?", (caminho,))
            cursor.execute("DELETE FROM pastas_ocultas WHERE caminho = ?", (caminho,))
            conn.commit()
            conn.close()
        except Exception as e:
            InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=2500)

    def _sincronizar_pasta(self, caminho, recursivo=True):
        """Sincroniza arquivos da pasta com o banco, removendo os que já saíram da pasta/disco.
        IMPORTANTE: só remove registros que pertencem a ESTA raiz, preservando registros de outras raízes."""
        ext_video = {".mp4", ".mkv", ".avi", ".mov", ".webm"}
        ext_foto = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
        ext_audio = {".mp3", ".wav", ".ogg", ".m4a", ".flac"}
        ext_validas = ext_video | ext_foto | ext_audio

        pasta_alvo = os.path.normpath(caminho)
        pasta_alvo_lower = pasta_alvo.lower()

        arquivos_no_disco = set()
        notificar_status(self, f"Varrendo {os.path.basename(pasta_alvo) or pasta_alvo}...", 15)

        try:
            varredura = os.walk(pasta_alvo) if recursivo else [(pasta_alvo, [], os.listdir(pasta_alvo))]
            for raiz_dir, _, arquivos in varredura:
                for nome_arq in arquivos:
                    caminho_completo = os.path.join(raiz_dir, nome_arq)
                    if not os.path.isfile(caminho_completo):
                        continue
                    if os.path.splitext(nome_arq)[1].lower() in ext_validas:
                        arquivos_no_disco.add(os.path.normpath(caminho_completo))
        except Exception as e:
            print(f"Erro ao listar pasta: {e}")
            notificar_status(self, "Pronto", None)
            return

        notificar_status(self, "Sincronizando com o banco...", 50)

        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT id, caminho FROM midias WHERE tipo != 'pasta'")
            todos_registros = cursor.fetchall()

            existentes_no_banco = set()
            for reg_id, cam_db in todos_registros:
                cam_norm = os.path.normpath(cam_db)
                cam_lower = cam_norm.lower()

                # Só consideramos registros que pertencem a ESTA raiz (escopo limitado)
                pertence_a_esta_raiz = (
                    cam_lower.startswith(pasta_alvo_lower + os.sep.lower())
                    or cam_lower == pasta_alvo_lower
                )
                if not pertence_a_esta_raiz:
                    # Registro de outra raiz — preserva
                    existentes_no_banco.add(cam_lower)
                    continue

                if not recursivo:
                    pertence_escopo = (os.path.dirname(cam_lower) == pasta_alvo_lower)
                else:
                    pertence_escopo = True

                if pertence_escopo:
                    if cam_norm not in arquivos_no_disco or not os.path.exists(cam_norm):
                        cursor.execute("DELETE FROM midias WHERE id = ?", (reg_id,))
                    else:
                        existentes_no_banco.add(cam_lower)

            notificar_status(self, "Inserindo novos registros...", 80)

            novos_registros = []
            for caminho_completo in sorted(arquivos_no_disco):
                if caminho_completo.lower() in existentes_no_banco:
                    continue
                nome_arq = os.path.basename(caminho_completo)
                ext = os.path.splitext(nome_arq)[1].lower()
                if ext in ext_video:
                    tipo = "video"
                elif ext in ext_foto:
                    tipo = "foto"
                elif ext in ext_audio:
                    tipo = "audio"
                else:
                    continue
                tamanho = os.path.getsize(caminho_completo)
                nome_sem_ext = os.path.splitext(nome_arq)[0]
                data_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                novos_registros.append((caminho_completo, nome_sem_ext, tipo, tamanho, data_agora))

            if novos_registros:
                cursor.executemany(
                    "INSERT OR IGNORE INTO midias (caminho, nome, tipo, tamanho, data_adicionado) VALUES (?, ?, ?, ?, ?)",
                    novos_registros
                )

            conn.commit()
            conn.close()
            notificar_status(self, "Biblioteca atualizada", 100)
        except Exception as e:
            print(f"Erro ao sincronizar pasta: {e}")

            
    def _limpar_busca(self):
        self.termo_busca = ""
        self.lbl_filtro_ativo.setText("")
        self.btn_limpar_busca.setVisible(False)
        try:
            self.parent_app.entry_busca.clear()
            self.parent_app.entry_busca.setVisible(False)
        except Exception:
            pass
        # Volta para a raiz virtual (se houver 2+ raízes) ou para a raiz principal
        if len(self._pastas_raiz()) > 1:
            self.pasta_atual = None
        else:
            self.pasta_atual = self._pasta_raiz()
        self._carregar_pasta(self.pasta_atual)

    def _toggle_selecao(self, caminho, event=None):
            botao_direito = bool(event and event.button() == Qt.MouseButton.RightButton)
            if botao_direito:
                if caminho not in self.itens_selecionados:
                    self.itens_selecionados = {caminho}
                    self.ultimo_selecionado = caminho
                    self._atualizar_visual_selecao()
                return

            caminhos_visiveis = self._caminhos_visiveis_na_grade()
            ctrl = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier) if event else False
            shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier) if event else False

            if shift and self.ultimo_selecionado and caminho in caminhos_visiveis and self.ultimo_selecionado in caminhos_visiveis:
                idx_a = caminhos_visiveis.index(self.ultimo_selecionado)
                idx_b = caminhos_visiveis.index(caminho)
                ini, fim = min(idx_a, idx_b), max(idx_a, idx_b)
                intervalo = caminhos_visiveis[ini:fim + 1]
                if ctrl:
                    self.itens_selecionados.update(intervalo)
                else:
                    self.itens_selecionados = set(intervalo)
            elif ctrl:
                if caminho in self.itens_selecionados:
                    self.itens_selecionados.remove(caminho)
                else:
                    self.itens_selecionados.add(caminho)
                self.ultimo_selecionado = caminho
            else:
                self.itens_selecionados = {caminho}
                self.ultimo_selecionado = caminho

            self._atualizar_visual_selecao()

    def _caminhos_visiveis_na_grade(self):
        lista = []
        for i in range(self.flow_layout.count()):
            item = self.flow_layout.itemAt(i)
            if item and item.widget():
                cam = getattr(item.widget(), "_caminho_item", None)
                if cam:
                    lista.append(cam)
        return lista

    def _atualizar_visual_selecao(self):
        for i in range(self.flow_layout.count()):
            item = self.flow_layout.itemAt(i)
            if item and item.widget():
                w = item.widget()
                caminho = getattr(w, "_caminho_item", None)
                if caminho in self.itens_selecionados:
                    w.setStyleSheet(estilo_tema("border: 2px solid #2563eb; border-radius: 6px; background-color: rgba(37, 99, 235, 0.12);"))
                else:
                    w.setStyleSheet(estilo_tema(""))
        self._atualizar_info_status()

    def limpar_selecao(self):
        self.itens_selecionados.clear()
        self.ultimo_selecionado = None
        self._atualizar_visual_selecao()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos_grid = self.container_grid.mapFrom(self, event.pos())
            clicou_em_card = False
            for i in range(self.flow_layout.count()):
                item = self.flow_layout.itemAt(i)
                if item and item.widget() and item.widget().geometry().contains(pos_grid):
                    clicou_em_card = True
                    break
            if not clicou_em_card:
                if not (event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)):
                    self.limpar_selecao()
                self._drag_start_pos = event.pos()
                if not hasattr(self, "_rubber_band"):
                    from PyQt6.QtWidgets import QRubberBand
                    self._rubber_band = QRubberBand(QRubberBand.Shape.Rectangle, self)
                from PyQt6.QtCore import QRect
                self._rubber_band.setGeometry(QRect(self._drag_start_pos, QSize()))
                self._rubber_band.show()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if hasattr(self, "_rubber_band") and self._rubber_band.isVisible() and hasattr(self, "_drag_start_pos"):
            from PyQt6.QtCore import QRect
            rect_local = QRect(self._drag_start_pos, event.pos()).normalized()
            self._rubber_band.setGeometry(rect_local)

            selecionados_box = set()
            for i in range(self.flow_layout.count()):
                item = self.flow_layout.itemAt(i)
                if item and item.widget():
                    w = item.widget()
                    top_left_na_bib = self.container_grid.mapTo(self, w.geometry().topLeft())
                    rect_card = QRect(top_left_na_bib, w.geometry().size())
                    if rect_local.intersects(rect_card):
                        cam = getattr(w, "_caminho_item", None)
                        if cam:
                            selecionados_box.add(cam)

            if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self.itens_selecionados.update(selecionados_box)
            else:
                self.itens_selecionados = selecionados_box
            self._atualizar_visual_selecao()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if hasattr(self, "_rubber_band") and self._rubber_band.isVisible():
            self._rubber_band.hide()
            if self.itens_selecionados:
                self.ultimo_selecionado = next(iter(self.itens_selecionados))
        super().mouseReleaseEvent(event)

    def _clipboard_copiar(self, tipo, caminho):
        caminhos = list(self.itens_selecionados) if (len(self.itens_selecionados) > 1 and caminho in self.itens_selecionados) else [caminho]
        self.parent_app.clipboard_item = {
            "tipo": "lote" if len(caminhos) > 1 else tipo,
            "caminhos": caminhos,
            "modo": "copy",
            "nome": os.path.basename(caminho)
        }
        nome_exibicao = os.path.basename(caminho) if len(caminhos) == 1 else f"{len(caminhos)} itens"
        notificar_status(self, f"Cópia - '{nome_exibicao}'", None)
        InfoBar.success(
            title="Copiado",
            content=f"{len(caminhos)} item(ns) copiado(s). Use 'Colar' em outra pasta.",
            parent=self, duration=2000
        )

    def _clipboard_recortar(self, tipo, caminho):
        caminhos = list(self.itens_selecionados) if (len(self.itens_selecionados) > 1 and caminho in self.itens_selecionados) else [caminho]
        self.parent_app.clipboard_item = {
            "tipo": "lote" if len(caminhos) > 1 else tipo,
            "caminhos": caminhos,
            "modo": "cut",
            "nome": os.path.basename(caminho)
        }
        nome_exibicao = os.path.basename(caminho) if len(caminhos) == 1 else f"{len(caminhos)} itens"
        notificar_status(self, f"Recorte - '{nome_exibicao}'", None)
        InfoBar.success(
            title="Recortado",
            content=f"{len(caminhos)} item(ns) recortado(s). Use 'Colar' para mover.",
            parent=self, duration=2000
        )

    def _clipboard_colar(self):
        clip = getattr(self.parent_app, "clipboard_item", None)
        if not clip:
            InfoBar.warning(title="Clipboard vazio", content="Nada para colar.", parent=self, duration=1500)
            return

        origens_raw = clip.get("caminhos") or ([clip["caminho"]] if "caminho" in clip else [])
        # Garante ordem única sem duplicatas acidentais
        origens = []
        vistos = set()
        for p in origens_raw:
            p_norm = os.path.normpath(p)
            if p_norm.lower() not in vistos:
                vistos.add(p_norm.lower())
                origens.append(p_norm)

        destino_dir = os.path.normpath(self.pasta_atual)
        processados = 0
        total_origens = max(1, len(origens))

        conn = conectar_db()
        cursor = conn.cursor()

        try:
            for idx, origem in enumerate(origens, 1):
                if not os.path.exists(origem):
                    continue

                eh_pasta = os.path.isdir(origem)
                nome_base = os.path.basename(origem)
                destino = os.path.join(destino_dir, nome_base)

                pct = int((idx / total_origens) * 100)
                acao_prog = "Copiando" if clip["modo"] == "copy" else "Movendo"
                notificar_status(self, f"{acao_prog} '{nome_base}'... {pct}%", pct)

                if destino_dir.lower().startswith(origem.lower() + os.sep.lower()):
                    InfoBar.error(
                        title="Operação inválida",
                        content=f"Não é possível colar '{nome_base}' dentro de si mesmo.",
                        parent=self, duration=2500
                    )
                    continue

                if os.path.normpath(destino).lower() != origem.lower():
                    base, ext = (nome_base, "") if eh_pasta else os.path.splitext(nome_base)
                    i = 1
                    while os.path.exists(destino):
                        destino = os.path.join(destino_dir, f"{base} ({i}){ext}")
                        i += 1

                cursor.execute(
                    "SELECT nome, tags, favorito, data_adicionado, oculto FROM midias WHERE LOWER(caminho) = LOWER(?)",
                    (origem,)
                )
                row = cursor.fetchone()
                nome_banco = row[0] if (row and row[0]) else (nome_base if eh_pasta else os.path.splitext(nome_base)[0])
                tags_antigas = row[1] if (row and row[1]) else ""
                favorito_antigo = row[2] if row else 0
                data_original = row[3] if (row and row[3]) else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                oculto_antigo = row[4] if row else 0

                if os.path.normpath(destino).lower() != origem.lower():
                    if clip["modo"] == "copy":
                        if eh_pasta:
                            shutil.copytree(origem, destino)
                        else:
                            shutil.copy2(origem, destino)
                    else:
                        shutil.move(origem, destino)
                        cursor.execute("DELETE FROM midias WHERE LOWER(caminho) = LOWER(?)", (origem,))
                        cursor.execute("DELETE FROM pastas_ocultas WHERE LOWER(caminho) = LOWER(?)", (origem,))

                if eh_pasta:
                    tipo = "pasta"
                    tamanho = 0
                else:
                    ext = os.path.splitext(destino)[1].lower()
                    if ext in {".mp4", ".mkv", ".avi", ".mov", ".webm"}:
                        tipo = "video"
                    elif ext in {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}:
                        tipo = "foto"
                    elif ext in {".mp3", ".wav", ".ogg", ".m4a", ".flac"}:
                        tipo = "audio"
                    else:
                        tipo = "arquivo"
                    tamanho = os.path.getsize(destino) if os.path.isfile(destino) else 0

                cursor.execute("DELETE FROM midias WHERE LOWER(caminho) = LOWER(?)", (destino,))
                cursor.execute(
                    "INSERT INTO midias (caminho, nome, tipo, tamanho, oculto, tags, favorito, data_adicionado) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (destino, nome_banco, tipo, tamanho, oculto_antigo, tags_antigas, favorito_antigo, data_original)
                )
                processados += 1

            conn.commit()
        except Exception as e:
            conn.rollback()
            notificar_status(self, "Erro ao colar itens", None)
            InfoBar.error(title="Erro ao colar", content=str(e), parent=self, duration=3000)
        finally:
            conn.close()

        if clip["modo"] == "cut" and processados > 0:
            self.parent_app.clipboard_item = None

        if processados > 0:
            acao_txt = "colado(s)" if clip["modo"] == "copy" else "movido(s)"
            notificar_status(self, f"{processados} item(ns) {acao_txt}", None)
            InfoBar.success(
                title="Concluído",
                content=f"{processados} item(ns) {acao_txt} com sucesso.",
                parent=self, duration=2000
            )
            self._carregar_pasta(self.pasta_atual)
        else:
            notificar_status(self, "Sistema pronto", None)


# ------------------------------------------------------------------------------
# 8.4 TELA: PESQUISA
# ------------------------------------------------------------------------------
class PesquisaInterface(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_app = parent
        self.setObjectName("pesquisaInterface")
        self.setStyleSheet(estilo_tema("QWidget#pesquisaInterface { background: transparent; }"))
        self.data_inicio = None
        self.data_fim = None
        self._todas_outras_tags = []

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(estilo_tema("QScrollArea { border: none; background: transparent; }"))
        container = QWidget()
        container.setStyleSheet(estilo_tema("background: transparent;"))
        self.layout_principal = QVBoxLayout(container)
        self.layout_principal.setSpacing(15)
        self.layout_principal.setContentsMargins(30, 25, 30, 30)
        scroll.setWidget(container)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        self.title = TitleLabel(ui('Pesquisa'), self)
        self.layout_principal.addWidget(self.title)
        self.subtitle = SubtitleLabel(ui('Busque por nome ou tag, explore populares ou abra itens recentes.'), self)
        self.layout_principal.addWidget(self.subtitle)

        # Card principal de busca
        card_busca = CardWidget(self)
        busca_card_layout = QVBoxLayout(card_busca)
        busca_card_layout.setContentsMargins(20, 18, 20, 18)
        busca_card_layout.setSpacing(12)

        # Filtro de período
        linha_data = QHBoxLayout()
        linha_data.addWidget(BodyLabel(ui('Período:'), card_busca))
        self.combo_periodo = ComboBox(card_busca)
        self.combo_periodo.addItems([
            ui('Qualquer período'),
            ui('Últimas 24 horas'),
            ui('Última semana'),
            ui('Último mês'),
            "Personalizado..."
        ])
        self.combo_periodo.currentIndexChanged.connect(self._on_periodo_mudou)
        linha_data.addWidget(self.combo_periodo)
        self.lbl_periodo_custom = CaptionLabel("", card_busca)
        linha_data.addWidget(self.lbl_periodo_custom)
        linha_data.addStretch()
        busca_card_layout.addLayout(linha_data)

        # Campo de texto e botões (campo com largura fixa, botões logo ao lado)
        linha_pesquisa = QHBoxLayout()
        linha_pesquisa.setSpacing(10)
        self.entry_pesquisa = LineEdit(card_busca)
        self.entry_pesquisa.setPlaceholderText(ui('Digite o nome da mídia ou tag para pesquisar...'))
        self.entry_pesquisa.setFixedHeight(42)
        self.entry_pesquisa.setFixedWidth(420)
        fonte_busca = QFont(self.entry_pesquisa.font())
        fonte_busca.setPointSize(11)
        self.entry_pesquisa.setFont(fonte_busca)
        self.entry_pesquisa.returnPressed.connect(self._disparar_pesquisa)
        linha_pesquisa.addWidget(self.entry_pesquisa)

        self.btn_lupa = PrimaryPushButton(FluentIcon.SEARCH, ui('Buscar'), card_busca)
        self.btn_lupa.setFixedHeight(42)
        self.btn_lupa.clicked.connect(self._disparar_pesquisa)
        linha_pesquisa.addWidget(self.btn_lupa)

        self.btn_filtros = PushButton(FluentIcon.FILTER, ui('Filtros'), card_busca)
        self.btn_filtros.setFixedHeight(42)
        self.btn_filtros.clicked.connect(self._abrir_filtros_tags)
        linha_pesquisa.addWidget(self.btn_filtros)
        linha_pesquisa.addStretch()
        busca_card_layout.addLayout(linha_pesquisa)

        # Tags populares
        cab_tags = QHBoxLayout()
        ic_tags = IconWidget(FluentIcon.TAG, card_busca)
        ic_tags.setFixedSize(18, 18)
        cab_tags.addWidget(ic_tags)
        cab_tags.addWidget(StrongBodyLabel(ui('Tags mais populares'), card_busca))
        cab_tags.addStretch()
        busca_card_layout.addLayout(cab_tags)

        self.container_tags_populares = QWidget(card_busca)
        self.container_tags_populares.setStyleSheet(estilo_tema("background: transparent;"))
        self.layout_tags_populares = FlowLayout(self.container_tags_populares, needAni=False)
        self.layout_tags_populares.setContentsMargins(0, 0, 0, 0)
        self.layout_tags_populares.setHorizontalSpacing(8)
        self.layout_tags_populares.setVerticalSpacing(8)
        busca_card_layout.addWidget(self.container_tags_populares)
        self.layout_principal.addWidget(card_busca)

        # Vistos recentemente
        self.card_recentes = CardWidget(self)
        recentes_layout = QVBoxLayout(self.card_recentes)
        recentes_layout.setContentsMargins(20, 15, 20, 15)
        recentes_layout.setSpacing(8)
        cab_rec = QHBoxLayout()
        ic_rec = IconWidget(FluentIcon.HISTORY, self.card_recentes)
        ic_rec.setFixedSize(24, 24)
        cab_rec.addWidget(ic_rec)
        cab_rec.addWidget(BodyLabel(ui('Vistos recentemente'), self.card_recentes))
        cab_rec.addStretch()
        recentes_layout.addLayout(cab_rec)
        self.lbl_recentes = BodyLabel(ui('Nenhum item recente encontrado.'), self.card_recentes)
        recentes_layout.addWidget(self.lbl_recentes)
        self.layout_principal.addWidget(self.card_recentes)
        self.layout_principal.addStretch()

        QTimer.singleShot(200, self._atualizar_dados_pesquisa)

    def _coletar_tags_ordenadas(self):
        contagem_tags = {}
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            if (self.parent_app
                    and not self.parent_app.mostrar_ocultos_global
                    and not self.parent_app.mostrar_ocultos_local):
                cursor.execute("SELECT tags FROM midias WHERE oculto = 0 AND tags != ''")
            else:
                cursor.execute("SELECT tags FROM midias WHERE tags != ''")
            linhas = cursor.fetchall()
            conn.close()
            for (tags_str,) in linhas:
                if not tags_str:
                    continue
                for raw_tag in tags_str.split(","):
                    tag = raw_tag.strip()
                    if tag:
                        chave = tag.lower()
                        if chave not in contagem_tags:
                            contagem_tags[chave] = {"nome": tag, "qtd": 0}
                        contagem_tags[chave]["qtd"] += 1
        except Exception as e:
            print(f"Erro ao ler tags na pesquisa: {e}")
        ordenadas = sorted(contagem_tags.values(), key=lambda item: (-item["qtd"], item["nome"].lower()))
        return [item["nome"] for item in ordenadas]

    def _limpar_flow(self, flow):
        while flow.count():
            item = flow.takeAt(0)
            if item is None:
                continue
            w = item.widget() if hasattr(item, "widget") else item
            if isinstance(w, QWidget):
                w.hide()
                w.setParent(None)
                w.deleteLater()

    def _atualizar_dados_pesquisa(self):
        tags_ordenadas = self._coletar_tags_ordenadas()
        populares = tags_ordenadas[:6]
        self._todas_outras_tags = tags_ordenadas[6:] if len(tags_ordenadas) > 6 else tags_ordenadas
        self._limpar_flow(self.layout_tags_populares)

        if populares:
            for tag in populares:
                btn = PushButton(FluentIcon.TAG, tag, self.container_tags_populares)
                btn.setFixedHeight(32)
                btn.clicked.connect(lambda checked=False, t=tag: self._buscar_por_termo(t))
                self.layout_tags_populares.addWidget(btn)
        else:
            lbl_sem_tags = CaptionLabel(ui('Nenhuma tag cadastrada ainda.'), self.container_tags_populares)
            self.layout_tags_populares.addWidget(lbl_sem_tags)

        try:
            conn = conectar_db()
            cursor = conn.cursor()
            if (self.parent_app
                    and not self.parent_app.mostrar_ocultos_global
                    and not self.parent_app.mostrar_ocultos_local):
                cursor.execute("SELECT nome, tipo FROM midias WHERE oculto = 0 ORDER BY id DESC LIMIT 5")
            else:
                cursor.execute("SELECT nome, tipo FROM midias ORDER BY id DESC LIMIT 5")
            recentes = cursor.fetchall()
            conn.close()
            if recentes:
                texto = "\n".join(
                    f"{'🎬' if t == 'video' else '📸' if t == 'foto' else '🎵'}  {n[:60]}"
                    for n, t in recentes
                )
                self.lbl_recentes.setText(texto)
            else:
                self.lbl_recentes.setText(ui('Nenhum item recente encontrado.'))
        except Exception as e:
            print(f"Erro ao carregar recentes na pesquisa: {e}")

    def _abrir_filtros_tags(self):
        dialog = FiltrosTagsDialog(self.parent_app, self)
        if dialog.exec():
            tag = dialog.tag_selecionada()
            if tag:
                self._buscar_por_termo(tag)
            else:
                InfoBar.warning(
                    title="Nenhuma tag selecionada",
                    content="Selecione uma tag na tabela antes de aplicar.",
                    parent=self, duration=2000
                )

    def _disparar_pesquisa(self):
        termo = self.entry_pesquisa.text().strip()
        if not termo:
            InfoBar.warning(
                title="Busca vazia",
                content="Digite um termo ou escolha uma tag.",
                parent=self, duration=2000
            )
            return
        self._buscar_por_termo(termo)

    def _buscar_por_termo(self, termo):
        if not self.parent_app:
            return
        self.entry_pesquisa.setText(termo)
        try:
            self.parent_app.entry_busca.setText(termo)
            self.parent_app.entry_busca.setVisible(True)
        except Exception:
            pass
        self.parent_app.biblioteca_interface.aplicar_busca(termo)
        try:
            self.parent_app.switchTo(self.parent_app.biblioteca_interface)
        except Exception:
            pass

    def showEvent(self, event):
        super().showEvent(event)
        self._atualizar_dados_pesquisa()

    def _on_periodo_mudou(self, idx):
        hoje = datetime.now()
        if idx == 0:
            self.data_inicio = None
            self.data_fim = None
            self.lbl_periodo_custom.setText("")
        elif idx == 1:
            self.data_inicio = (hoje - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
            self.data_fim = hoje.strftime("%Y-%m-%d %H:%M:%S")
            self.lbl_periodo_custom.setText("últimas 24h")
        elif idx == 2:
            self.data_inicio = (hoje - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
            self.data_fim = hoje.strftime("%Y-%m-%d %H:%M:%S")
            self.lbl_periodo_custom.setText("últimos 7 dias")
        elif idx == 3:
            self.data_inicio = (hoje - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
            self.data_fim = hoje.strftime("%Y-%m-%d %H:%M:%S")
            self.lbl_periodo_custom.setText("últimos 30 dias")
        elif idx == 4:
            ini, ok1 = QInputDialog.getText(
                self, "Data inicial", "AAAA-MM-DD:",
                text=(hoje - timedelta(days=7)).strftime("%Y-%m-%d")
            )
            if not ok1:
                self.combo_periodo.setCurrentIndex(0)
                return
            fim, ok2 = QInputDialog.getText(
                self, "Data final", "AAAA-MM-DD:",
                text=hoje.strftime("%Y-%m-%d")
            )
            if not ok2:
                self.combo_periodo.setCurrentIndex(0)
                return
            self.data_inicio = f"{ini.strip()} 00:00:00"
            self.data_fim = f"{fim.strip()} 23:59:59"
            self.lbl_periodo_custom.setText(f"{ini.strip()} → {fim.strip()}")


# ------------------------------------------------------------------------------
# 8.5 TELA: LIXEIRA
# ------------------------------------------------------------------------------
class LixeiraInterface(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_app = parent
        self.setObjectName("lixeiraInterface")
        self.setStyleSheet(estilo_tema("QWidget#lixeiraInterface { background: transparent; }"))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 30)
        layout.setSpacing(15)

        self.title = TitleLabel(ui('Lixeira'), self)
        layout.addWidget(self.title)
        self.subtitle = SubtitleLabel(
            ui('Itens excluídos recentemente. Serão apagados permanentemente ao fechar o app.'), self
        )
        layout.addWidget(self.subtitle)

        # Barra de ações
        barra = QHBoxLayout()
        self.btn_restaurar = PushButton(FluentIcon.ACCEPT, ui('Restaurar selecionado'), self)
        self.btn_restaurar.clicked.connect(self._restaurar_selecionado)
        barra.addWidget(self.btn_restaurar)

        self.btn_excluir_def = PushButton(FluentIcon.DELETE, ui('Excluir permanentemente'), self)
        self.btn_excluir_def.clicked.connect(self._excluir_permanente)
        barra.addWidget(self.btn_excluir_def)

        barra.addStretch()
        self.lbl_info = BodyLabel(ui('0 itens na lixeira'), self)
        barra.addWidget(self.lbl_info)
        layout.addLayout(barra)

        # Tabela
        self.tabela = TableWidget(self)
        self.tabela.setColumnCount(5)
        self.tabela.setHorizontalHeaderLabels(["Tipo", ui('Nome'), ui('Tamanho'), "Caminho original", "Excluído em"])
        self.tabela.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tabela.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.tabela.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela.setColumnWidth(0, 70)
        layout.addWidget(self.tabela, stretch=1)

    def showEvent(self, event):
        super().showEvent(event)
        self._carregar()

    def _carregar(self):
        self.tabela.setRowCount(0)
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, caminho_original, nome, tipo, tamanho, tags, favorito, data_exclusao, caminho_temp "
                "FROM lixeira ORDER BY id DESC"
            )
            itens = cursor.fetchall()
            conn.close()
        except Exception:
            itens = []

        self.tabela.setRowCount(len(itens))
        for row, (id_, caminho_orig, nome, tipo, tamanho, tags, favorito, data_exc, caminho_temp) in enumerate(itens):
            icone = "🎬" if tipo == "video" else "📸" if tipo == "foto" else "🎵" if tipo == "audio" else "📁"
            item_icone = QTableWidgetItem(icone)
            item_icone.setTextAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
            item_icone.setData(Qt.ItemDataRole.UserRole, {
                "id": id_,
                "temp": caminho_temp,
                "orig": caminho_orig,
                "nome": nome,
                "tipo": tipo,
                "tamanho": tamanho,
                "tags": tags or "",
                "favorito": favorito or 0
            })
            self.tabela.setItem(row, 0, item_icone)
            self.tabela.setItem(row, 1, QTableWidgetItem(nome or ""))
            self.tabela.setItem(row, 2, QTableWidgetItem(formatar_bytes(tamanho or 0)))
            self.tabela.setItem(row, 3, QTableWidgetItem(caminho_orig or ""))
            self.tabela.setItem(row, 4, QTableWidgetItem(data_exc or ""))

        self.lbl_info.setText(f"{len(itens)} itens na lixeira")

    def _item_selecionado(self):
        rows = self.tabela.selectionModel().selectedRows()
        if not rows:
            return None
        return self.tabela.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)

    def _restaurar_selecionado(self):
            dados = self._item_selecionado()
            if not dados:
                InfoBar.warning(title="Atenção", content="Selecione um item.", parent=self, duration=1500)
                return
            try:
                if not os.path.exists(dados["temp"]):
                    InfoBar.error(
                        title=ui('Erro'), content="Arquivo temporário não encontrado.",
                        parent=self, duration=2500
                    )
                    return
                destino = dados["orig"]
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                shutil.move(dados["temp"], destino)

                conn = conectar_db()
                cursor = conn.cursor()
                if dados["tipo"] != "pasta":
                    cursor.execute(
                        "INSERT OR IGNORE INTO midias (caminho, nome, tipo, tamanho, tags, favorito, data_adicionado) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (destino, dados["nome"], dados["tipo"], dados["tamanho"] or 0,
                        dados["tags"], dados["favorito"], datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                    )
                cursor.execute("DELETE FROM lixeira WHERE id = ?", (dados["id"],))
                conn.commit()
                conn.close()

                InfoBar.success(
                    title="Restaurado", content=f"'{dados['nome']}' restaurado.",
                    parent=self, duration=2000
                )
                self._carregar()
            except Exception as e:
                InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=2500)

    def _excluir_permanente(self):
        dados = self._item_selecionado()
        if not dados:
            InfoBar.warning(title="Atenção", content="Selecione um item.", parent=self, duration=1500)
            return
        confirm = MessageBox(
            title=ui('Excluir permanentemente'),
            content=f"Apagar '{dados['nome']}' definitivamente?",
            parent=self
        )
        if confirm.exec():
            try:
                if os.path.exists(dados["temp"]):
                    if os.path.isdir(dados["temp"]):
                        shutil.rmtree(dados["temp"])
                    else:
                        os.remove(dados["temp"])
                conn = conectar_db()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM lixeira WHERE id = ?", (dados["id"],))
                conn.commit()
                conn.close()
                self._carregar()
            except Exception as e:
                InfoBar.error(title=ui('Erro'), content=str(e), parent=self, duration=2500)

#==============================================================================
#8.6 TELA: VISUALIZADOR DE MÍDIA INTERNO
#==============================================================================
_CACHE_RESOLUCAO_VIDEO = {}   # caminho -> "1920×1080" (ou "—" se não foi possível ler)

def formatar_tamanho_arquivo(n):
    """Tamanho legível com 2 casas decimais (ex.: 28.35 KB)."""
    try:
        n = float(n)
    except Exception:
        return "0 B"
    for unidade in ["B", "KB", "MB", "GB", "TB"]:
        if abs(n) < 1024:
            return f"{int(n)} B" if unidade == "B" else f"{n:.2f} {unidade}"
        n /= 1024
    return f"{n:.2f} PB"


class ResolucaoVideoWorker(QThread):
    """Descobre a resolução de um vídeo local usando o ffmpeg da pasta do aplicativo."""
    pronto = pyqtSignal(str, str)  # caminho, "1920×1080" (vazio se não conseguiu)

    def __init__(self, caminho, parent=None):
        super().__init__(parent)
        self.caminho = caminho

    def run(self):
        texto = ""
        try:
            ffmpeg = os.path.join(pasta_aplicativo(), "ffmpeg", "ffmpeg.exe")
            if os.path.exists(ffmpeg):
                r = subprocess.run(
                    [ffmpeg, "-hide_banner", "-i", self.caminho],
                    capture_output=True, timeout=10,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                saida = (r.stderr or b"").decode("utf-8", errors="ignore")
                for linha in saida.splitlines():
                    if "Video:" in linha:
                        m = re.search(r"[,\s](\d{2,5})x(\d{2,5})[,\s\[]", linha)
                        if m:
                            texto = f"{m.group(1)}×{m.group(2)}"
                            break
        except Exception as e:
            print(f"[ResolucaoVideoWorker] {e}")
        self.pronto.emit(self.caminho, texto)


class GaleriaThumbsWorker(QThread):
    """Gera (ou lê do cache) as miniaturas da galeria, uma por vez, em segundo plano."""
    thumb_pronta = pyqtSignal(int, str, QImage)  # token, caminho, imagem

    def __init__(self, token, itens, parent=None):
        super().__init__(parent)
        self.token = token
        self.itens = itens  # lista de (caminho, tipo)
        self._cancelado = False

    def cancelar(self):
        self._cancelado = True

    def run(self):
        for caminho, tipo in self.itens:
            if self._cancelado:
                return
            imagem = self._gerar(caminho, tipo)
            if self._cancelado:
                return
            self.thumb_pronta.emit(self.token, caminho, imagem)

    def _gerar(self, caminho, tipo):
        try:
            nome_hash = hashlib.md5(caminho.encode("utf-8")).hexdigest()
            pasta_cache = os.path.join(pasta_aplicativo(), "Data", "Thumbs")
            caminho_cache = os.path.join(pasta_cache, f"{nome_hash}.jpg")
            if os.path.exists(caminho_cache):
                img = QImage(caminho_cache)
                if not img.isNull():
                    return img
            os.makedirs(pasta_cache, exist_ok=True)

            if tipo == "foto":
                with Image.open(caminho) as im:
                    im = im.convert("RGB")
                    im.thumbnail((280, 200), Image.Resampling.LANCZOS)
                    im.save(caminho_cache, "JPEG", quality=85)
                return QImage(caminho_cache)

            if tipo == "video":
                ffmpeg = os.path.join(pasta_aplicativo(), "ffmpeg", "ffmpeg.exe")
                if os.path.exists(ffmpeg):
                    subprocess.run(
                        [ffmpeg, "-ss", "00:00:02", "-i", caminho, "-vframes", "1",
                         "-vf", "scale=280:200:force_original_aspect_ratio=decrease,pad=280:200:(ow-iw)/2:(oh-ih)/2",
                         "-y", caminho_cache],
                        capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW
                    )
                    if os.path.exists(caminho_cache):
                        return QImage(caminho_cache)
        except Exception as e:
            print(f"[GaleriaThumbsWorker] erro ao gerar miniatura: {e}")
        return QImage()


class GaleriaMidias(QWidget):
    """Coluna de miniaturas (fotos e vídeos) da pasta, no canto esquerdo do visualizador."""
    midia_selecionada = pyqtSignal(int)   # índice do item clicado

    LARGURA = 232
    EXT_FOTO = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("galeriaMidias")
        self.setFixedWidth(self.LARGURA)
        self.setStyleSheet(f"""
            QWidget#galeriaMidias {{
                background-color: {FLUENT_BARRA};
                border-right: 1px solid {FLUENT_BORDA};
            }}
        """)
        self._token = 0
        self._worker = None
        self._linhas = {}          # caminho -> linha na lista
        self._placeholders = {}    # tipo -> QPixmap

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 8, 6, 8)
        layout.setSpacing(0)

        self.lista = QListWidget(self)
        self.lista.setViewMode(QListWidget.ViewMode.IconMode)
        self.lista.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.lista.setMovement(QListWidget.Movement.Static)
        self.lista.setWrapping(True)
        self.lista.setUniformItemSizes(True)
        self.lista.setWordWrap(False)
        self.lista.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.lista.setIconSize(QSize(92, 66))
        self.lista.setGridSize(QSize(104, 100))
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lista.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.lista.setStyleSheet(f"""
            QListWidget {{ background: transparent; border: none; outline: none; }}
            QListWidget::item {{
                color: {FLUENT_TEXTO_SUAVE}; border-radius: 6px; padding: 4px;
            }}
            QListWidget::item:hover {{ background-color: {FLUENT_HOVER}; }}
            QListWidget::item:selected {{
                background-color: rgba(37, 99, 235, 0.28);
                color: {FLUENT_TEXTO};
                border: 1px solid {ACCENT_BLUE};
            }}
            QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
            QScrollBar::handle:vertical {{ background: #555555; border-radius: 4px; min-height: 30px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
        """)
        self.lista.itemClicked.connect(self._ao_clicar)
        layout.addWidget(self.lista)

    def _tipo(self, caminho):
        return "foto" if os.path.splitext(caminho)[1].lower() in self.EXT_FOTO else "video"

    def _placeholder(self, tipo):
        """Quadro escuro com um emoji, mostrado até a miniatura real ficar pronta."""
        if tipo not in self._placeholders:
            from PyQt6.QtGui import QPainter
            pix = QPixmap(92, 66)
            pix.fill(QColor("#2b2b2b"))
            painter = QPainter(pix)
            painter.setPen(QColor(FLUENT_TEXTO_SUAVE))
            fonte = painter.font()
            fonte.setPointSize(16)
            painter.setFont(fonte)
            painter.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, "🎬" if tipo == "video" else "📸")
            painter.end()
            self._placeholders[tipo] = pix
        return self._placeholders[tipo]

    def _cancelar_worker(self):
        if self._worker is not None:
            try:
                self._worker.cancelar()
            except Exception:
                pass
            self._worker = None

    def popular(self, caminhos, indice_atual=0):
        """Preenche a galeria. As miniaturas são geradas a partir do item atual, para frente."""
        from PyQt6.QtGui import QIcon
        self._cancelar_worker()
        self.lista.clear()
        self._linhas = {}
        for i, caminho in enumerate(caminhos):
            item = QListWidgetItem(QIcon(self._placeholder(self._tipo(caminho))), os.path.basename(caminho))
            item.setToolTip(os.path.basename(caminho))
            item.setData(Qt.ItemDataRole.UserRole, caminho)
            self.lista.addItem(item)
            self._linhas[caminho] = i

        if not caminhos:
            return
        indice_atual = max(0, min(indice_atual, len(caminhos) - 1))
        ordem = list(caminhos[indice_atual:]) + list(caminhos[:indice_atual])
        self._token += 1
        worker = GaleriaThumbsWorker(self._token, [(c, self._tipo(c)) for c in ordem], self)
        worker.thumb_pronta.connect(self._ao_thumb_pronta)
        worker.finished.connect(worker.deleteLater)
        self._worker = worker
        worker.start()

    def _ao_thumb_pronta(self, token, caminho, imagem):
        if token != self._token or imagem.isNull():
            return
        linha = self._linhas.get(caminho)
        if linha is None:
            return
        item = self.lista.item(linha)
        if item is None:
            return
        from PyQt6.QtGui import QIcon
        pix = QPixmap.fromImage(imagem).scaled(
            92, 66, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
        )
        item.setIcon(QIcon(pix))

    def definir_atual(self, indice):
        if 0 <= indice < self.lista.count():
            self.lista.setCurrentRow(indice)
            self.lista.scrollToItem(self.lista.item(indice))

    def limpar(self):
        self._cancelar_worker()
        self.lista.clear()
        self._linhas = {}

    def _ao_clicar(self, item):
        self.midia_selecionada.emit(self.lista.row(item))

class PhotoViewer(QWidget):
    """Visualizador de fotos com zoom real, pan e rotação."""
    zoom_alterado = pyqtSignal(float)   # percentual: 100.0 = tamanho real

    PASSO_ZOOM = 0.10
    ZOOM_MIN = 0.05
    ZOOM_MAX = 16.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap_original = None
        self._pixmap_exibicao = None   # imagem com a rotação aplicada
        self._cache_escala = None      # versão reduzida (quando zoom < 100%)
        self._cache_chave = None
        self._zoom = 1.0
        self._rotacao = 0
        self._modo_ajuste = True       # True enquanto a imagem está "ajustada à janela"
        self._arrastando = False
        self._ultimo_pos = None
        self._offset_x = 0
        self._offset_y = 0
        self._mensagem = ""
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setMouseTracking(True)

    # --- Carregar / limpar ---------------------------------------------------
    def carregar_imagem(self, caminho):
        self._mensagem = ""
        try:
            pix = QPixmap(caminho)
            if pix.isNull():
                self._pixmap_original = None
                self._pixmap_exibicao = None
                self._mensagem = "❌ Imagem inválida"
                self.update()
                return
            self._pixmap_original = pix
            self._rotacao = 0
            self._reconstruir_exibicao()
            self.ajustar_janela()
        except Exception as e:
            print(f"[PhotoViewer] erro ao carregar imagem: {e}")
            self._pixmap_original = None
            self._pixmap_exibicao = None
            self._mensagem = "❌ Erro ao carregar"
            self.update()

    def limpar(self):
        """Libera a imagem da memória e volta o visualizador ao estado inicial."""
        self._pixmap_original = None
        self._pixmap_exibicao = None
        self._cache_escala = None
        self._cache_chave = None
        self._zoom = 1.0
        self._rotacao = 0
        self._modo_ajuste = True
        self._arrastando = False
        self._ultimo_pos = None
        self._offset_x = 0
        self._offset_y = 0
        self._mensagem = ""
        self.update()

    # --- Zoom ----------------------------------------------------------------
    def zoom_percentual(self):
        return self._zoom * 100.0

    def _definir_zoom(self, novo, manual=True):
        self._zoom = max(self.ZOOM_MIN, min(self.ZOOM_MAX, novo))
        if manual:
            self._modo_ajuste = False
        self._cache_chave = None
        self.update()
        self.zoom_alterado.emit(self._zoom * 100.0)

    def zoom_in(self):
        self._definir_zoom(self._zoom + self.PASSO_ZOOM)

    def zoom_out(self):
        self._definir_zoom(self._zoom - self.PASSO_ZOOM)

    def tamanho_original(self):
        """100%: tamanho real dos pixels."""
        self._offset_x = 0
        self._offset_y = 0
        self._definir_zoom(1.0)

    def ajustar_janela(self):
        """Ajusta à janela (imagens menores que a área ficam em 100%)."""
        self._modo_ajuste = True
        self._offset_x = 0
        self._offset_y = 0
        self._aplicar_ajuste()

    def _aplicar_ajuste(self):
        pix = self._pixmap_exibicao
        if pix is None or pix.isNull() or self.width() < 10 or self.height() < 10:
            return
        fit = min(self.width() / pix.width(), self.height() / pix.height())
        self._definir_zoom(min(1.0, fit), manual=False)

    def rotacionar(self):
        self._rotacao = (self._rotacao + 90) % 360
        self._reconstruir_exibicao()
        if self._modo_ajuste:
            self._offset_x = 0
            self._offset_y = 0
            self._aplicar_ajuste()
        else:
            self.update()

    def _reconstruir_exibicao(self):
        from PyQt6.QtGui import QTransform
        if self._pixmap_original is None:
            self._pixmap_exibicao = None
            return
        if self._rotacao:
            self._pixmap_exibicao = self._pixmap_original.transformed(
                QTransform().rotate(self._rotacao), Qt.TransformationMode.SmoothTransformation
            )
        else:
            self._pixmap_exibicao = self._pixmap_original
        self._cache_chave = None

    # --- Desenho -------------------------------------------------------------
    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter
        from PyQt6.QtCore import QRectF
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(FLUENT_FUNDO))
        pix = self._pixmap_exibicao
        if pix is None or pix.isNull():
            if self._mensagem:
                painter.setPen(QColor(FLUENT_TEXTO_SUAVE))
                painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._mensagem)
            painter.end()
            return

        largura = pix.width() * self._zoom
        altura = pix.height() * self._zoom
        x = (self.width() - largura) / 2 + self._offset_x
        y = (self.height() - altura) / 2 + self._offset_y
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        if self._zoom < 1.0:
            chave = (round(self._zoom, 4), self._rotacao, pix.cacheKey())
            if self._cache_chave != chave:
                self._cache_escala = pix.scaled(
                    max(1, int(largura)), max(1, int(altura)),
                    Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
                self._cache_chave = chave
            painter.drawPixmap(int(x), int(y), self._cache_escala)
        else:
            painter.drawPixmap(QRectF(x, y, largura, altura), pix, QRectF(pix.rect()))
        painter.end()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._modo_ajuste:
            self._aplicar_ajuste()

    # --- Mouse ---------------------------------------------------------------
    def wheelEvent(self, event):
        if event.angleDelta().y() > 0:
            self.zoom_in()
        else:
            self.zoom_out()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._arrastando = True
            self._ultimo_pos = event.pos()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self._arrastando and self._ultimo_pos:
            delta = event.pos() - self._ultimo_pos
            self._offset_x += delta.x()
            self._offset_y += delta.y()
            self._ultimo_pos = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        self._arrastando = False
        self._ultimo_pos = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

# ==============================================================================
# SETTINGS PANEL (engrenagem estilo YouTube)
# ==============================================================================
class SettingsSubmenu(QWidget):
    """Submenu deslizante que aparece ao clicar em uma opção do SettingsPanel."""

    def __init__(self, chave, titulo, opcoes, pai_panel, parent=None):
        super().__init__(parent)
        self.chave = chave
        self.pai_panel = pai_panel
        self._opcoes = opcoes

        # Fundo SÓLIDO no tema escuro padrão
        self.setObjectName("settingsSubmenu")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(self.backgroundRole(), QColor(FLUENT_PAINEL))
        self.setPalette(palette)
        self.setStyleSheet(f"""
            QWidget#settingsSubmenu {{
                background-color: {FLUENT_PAINEL};
                border: none;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Cabeçalho com botão voltar
        header = QWidget(self)
        header.setObjectName("settingsSubmenuHeader")
        header.setFixedHeight(40)
        header.setStyleSheet(f"""
            QWidget#settingsSubmenuHeader {{
                background-color: {FLUENT_PAINEL};
                border-bottom: 1px solid {FLUENT_BORDA};
            }}
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(10, 0, 12, 0)

        btn_voltar = ToolButton(FluentIcon.LEFT_ARROW, self)
        btn_voltar.setFixedSize(28, 28)
        btn_voltar.clicked.connect(self._voltar)
        header_layout.addWidget(btn_voltar)

        lbl_titulo = BodyLabel(titulo, self)
        lbl_titulo.setStyleSheet(f"color: {FLUENT_TEXTO}; background: transparent;")
        header_layout.addWidget(lbl_titulo)
        header_layout.addStretch()

        layout.addWidget(header)

        # Lista de opções (fundo sólido também na área de rolagem)
        scroll = QScrollArea(self)
        scroll.setObjectName("settingsSubmenuScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"""
            QScrollArea#settingsSubmenuScroll {{
                border: none;
                background-color: {FLUENT_PAINEL};
            }}
        """)
        scroll.viewport().setStyleSheet(f"background-color: {FLUENT_PAINEL};")

        self._container = QWidget(scroll)
        self._container.setObjectName("settingsSubmenuContainer")
        self._container.setStyleSheet(
            f"QWidget#settingsSubmenuContainer {{ background-color: {FLUENT_PAINEL}; }}"
        )
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setContentsMargins(8, 8, 8, 8)
        self._container_layout.setSpacing(2)

        scroll.setWidget(self._container)
        layout.addWidget(scroll, stretch=1)

        self.repopular_opcoes(opcoes)

    def repopular_opcoes(self, opcoes):
        self._opcoes = opcoes
        while self._container_layout.count():
            item = self._container_layout.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()

        for texto, valor in opcoes:
            btn = PushButton(str(texto), self._container)
            btn.setFixedHeight(34)
            btn.setStyleSheet(f"""
                PushButton {{
                    background-color: {FLUENT_PAINEL};
                    color: {FLUENT_TEXTO};
                    border: none;
                    border-radius: 4px;
                    text-align: left;
                    padding-left: 12px;
                }}
                PushButton:hover {{ background-color: {FLUENT_HOVER}; }}
                PushButton:pressed {{ background-color: {FLUENT_CABECALHO}; }}
            """)
            btn.clicked.connect(lambda checked=False, v=valor, t=str(texto): self._selecionar(v, t))
            self._container_layout.addWidget(btn)

        self._container_layout.addStretch()

    def _selecionar(self, valor, texto):
        if hasattr(self.pai_panel, "on_opcao_selecionada"):
            self.pai_panel.on_opcao_selecionada(self.chave, valor, texto)
        self._voltar()

    def _voltar(self):
        self.hide()
        if hasattr(self.pai_panel, "menu_principal"):
            self.pai_panel.menu_principal.show()
            self.pai_panel.update()

class SettingsPanel(QWidget):
    """Painel flutuante de configurações (engrenagem) estilo YouTube."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(300)
        self.setFixedHeight(340)
        self.setObjectName("settingsPanelRoot")

        # Fundo sólido para todo o painel (sem efeitos gráficos)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(self.backgroundRole(), QColor(FLUENT_PAINEL))
        self.setPalette(palette)

        self.setStyleSheet(f"""
            QWidget#settingsPanelRoot {{
                background-color: {FLUENT_PAINEL};
                border: 1px solid {FLUENT_BORDA};
                border-radius: 6px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)

        # Cabeçalho
        header = QWidget(self)
        header.setObjectName("settingsPanelHeader")
        header.setFixedHeight(42)
        header.setStyleSheet(f"""
            QWidget#settingsPanelHeader {{
                background-color: {FLUENT_CABECALHO};
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
            }}
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 0, 10, 0)
        icone = IconWidget(FluentIcon.SETTING, self)
        icone.setFixedSize(18, 18)
        header_layout.addWidget(icone)
        lbl_titulo = StrongBodyLabel(ui('Configurações'), self)
        lbl_titulo.setStyleSheet(f"color: {FLUENT_TEXTO}; background: transparent;")
        header_layout.addWidget(lbl_titulo)
        header_layout.addStretch()
        btn_fechar = ToolButton(FluentIcon.CLOSE, self)
        btn_fechar.setFixedSize(28, 28)
        btn_fechar.clicked.connect(self.hide)
        header_layout.addWidget(btn_fechar)
        layout.addWidget(header)

        self._valores_atuais = {
            "velocidade": "1.0x",
            "legenda": "Desativada",
            "audio": "Padrão",
            "proporcao": "Automática"
        }

        # Menu principal
        self.menu_principal = QWidget(self)
        self.menu_principal.setObjectName("settingsMenuPrincipal")
        self.menu_principal.setAutoFillBackground(True)
        menu_palette = self.menu_principal.palette()
        menu_palette.setColor(self.menu_principal.backgroundRole(), QColor(FLUENT_PAINEL))
        self.menu_principal.setPalette(menu_palette)
        self.menu_principal.setStyleSheet(
            f"QWidget#settingsMenuPrincipal {{ background-color: {FLUENT_PAINEL}; }}"
        )
        menu_layout = QVBoxLayout(self.menu_principal)
        menu_layout.setContentsMargins(8, 8, 8, 8)
        menu_layout.setSpacing(4)
        self._criar_opcao_menu(menu_layout, "Velocidade", FluentIcon.SPEED_HIGH, "velocidade")
        self._criar_opcao_menu(menu_layout, "Legenda", FluentIcon.LABEL, "legenda")
        self._criar_opcao_menu(menu_layout, "Faixa de áudio", FluentIcon.VOLUME, "audio")
        self._criar_opcao_menu(menu_layout, "Proporção", FluentIcon.ZOOM, "proporcao")
        menu_layout.addStretch()
        layout.addWidget(self.menu_principal, stretch=1)

        self._submenus = {}
        self.player_ref = None

    def _criar_opcao_menu(self, layout, texto, icone, chave):
        """Cria um botão de opção no menu principal."""
        btn = QWidget(self.menu_principal)
        btn.setObjectName("settingsItem")
        btn.setFixedHeight(42)
        btn.setStyleSheet(f"""
            QWidget#settingsItem {{
                background-color: {FLUENT_PAINEL};
                border-radius: 4px;
            }}
            QWidget#settingsItem:hover {{
                background-color: {FLUENT_HOVER};
            }}
        """)
        btn_layout = QHBoxLayout(btn)
        btn_layout.setContentsMargins(12, 0, 12, 0)
        btn_layout.setSpacing(10)
        ic = IconWidget(icone, btn)
        ic.setFixedSize(18, 18)
        btn_layout.addWidget(ic)
        lbl = BodyLabel(texto, btn)
        lbl.setStyleSheet(f"color: {FLUENT_TEXTO}; background: transparent;")
        btn_layout.addWidget(lbl)
        btn_layout.addStretch()
        lbl_valor = CaptionLabel(self._valores_atuais[chave], btn)
        lbl_valor.setStyleSheet(f"color: {FLUENT_TEXTO_SUAVE}; background: transparent;")
        btn_layout.addWidget(lbl_valor)
        seta = IconWidget(FluentIcon.RIGHT_ARROW, btn)
        seta.setFixedSize(14, 14)
        btn_layout.addWidget(seta)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.mousePressEvent = lambda e, c=chave: self._abrir_submenu(c)
        layout.addWidget(btn)
        setattr(self, f"_lbl_{chave}", lbl_valor)

    def _abrir_submenu(self, chave):
        if chave not in self._submenus:
            submenu = self._criar_submenu(chave)
            self._submenus[chave] = submenu
            self.layout().addWidget(submenu)
            submenu.hide()
        self.menu_principal.hide()
        for s in self._submenus.values():
            s.hide()
        self._submenus[chave].show()
        self._submenus[chave].raise_()
        self.update()

    def _criar_submenu(self, chave):
        titulos = {
            "velocidade": "Velocidade",
            "legenda": "Legenda",
            "audio": "Faixa de áudio",
            "proporcao": "Proporção",
        }
        if chave == "velocidade":
            opcoes = [
                ("0.25x", 0.25),
                ("0.5x", 0.5),
                ("0.75x", 0.75),
                ("Normal (1.0x)", 1.0),
                ("1.25x", 1.25),
                ("1.5x", 1.5),
                ("2.0x", 2.0),
            ]
        elif chave == "legenda":
            opcoes = [
                ("Desativada", -1),
                ("Carregar arquivo...", "carregar"),
            ]
        elif chave == "audio":
            opcoes = [
                ("Padrão", -1),
            ]
        elif chave == "proporcao":
            opcoes = [
                ("Automática", "auto"),
                ("16:9", "16:9"),
                ("4:3", "4:3"),
                ("1:1", "1:1"),
                ("21:9", "21:9"),
            ]
        else:
            opcoes = []
        return SettingsSubmenu(chave, titulos.get(chave, chave.capitalize()), opcoes, self, self)

    def resetar_para_principal(self):
        for s in self._submenus.values():
            s.hide()
        self.menu_principal.show()

    def on_opcao_selecionada(self, chave, valor, texto):
        pass

    def atualizar_valor(self, chave, valor_texto):
        self._valores_atuais[chave] = valor_texto
        lbl = getattr(self, f"_lbl_{chave}", None)
        if lbl:
            lbl.setText(valor_texto)

    def set_player(self, player_ref):
        self.player_ref = player_ref


# ==============================================================================
# VIDEO VIEWER COM VLC
# ==============================================================================
class _VlcRenderFrame(QWidget):
    """Surface nativa dedicada ao VLC; só conecta o HWND depois de visível com geometria válida."""
    def __init__(self, viewer_ref, parent=None):
        super().__init__(parent)
        self._viewer_ref = viewer_ref
        # WA_DontCreateNativeAncestors ANTES de WA_NativeWindow: só esta surface vira nativa
        self.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        # Fundo preto sólido (aparece nas laterais de vídeos 9:16 e em qualquer área sem vídeo)
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(self.backgroundRole(), QColor("#000000"))
        self.setPalette(palette)
        self.setStyleSheet(estilo_tema("background-color: #000000;"))

    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#000000"))
        painter.end()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._viewer_ref._garantir_hwnd_vlc)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._viewer_ref._garantir_hwnd_vlc()

class _VideoArea(QWidget):
    """Área preta que contém a surface do VLC, centralizada na proporção do vídeo."""
    def __init__(self, viewer_ref, parent=None):
        super().__init__(parent)
        self._viewer_ref = viewer_ref
        self.setObjectName("videoArea")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(self.backgroundRole(), QColor("#000000"))
        self.setPalette(palette)
        self.setStyleSheet(estilo_tema("QWidget#videoArea { background-color: #000000; }"))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._viewer_ref._reposicionar_video()

class VideoViewer(QWidget):
    """Visualizador de vídeo usando apenas VLC embutido."""
    
    _aspecto_forcado = None     # proporção escolhida no menu (None = automática)
    _modo_tela_cheia = False    # True enquanto a tela cheia real está ativa
    _ultima_razao = None        # última proporção usada para posicionar o vídeo
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._caminho_video = None
        self._vlc_player = None
        self._hwnd_conectado = False
        
        # Layout principal
        self._layout_principal = QVBoxLayout(self)
        self._layout_principal.setContentsMargins(0, 0, 0, 0)
        self._layout_principal.setSpacing(0)
        
        # Verifica se VLC está disponível
        if not VLC_DISPONIVEL:
            lbl_erro = QLabel("VLC não disponível.\nVerifique a pasta vlc_embedded/.", self)
            lbl_erro.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_erro.setStyleSheet(f"background-color: #000000; color: {TEXT_MUTED}; font-size: 14px;")
            self._layout_principal.addWidget(lbl_erro)
            return
        
        # Inicializa player VLC
        self._inicializar_vlc_player()
    
    def _inicializar_vlc_player(self):
        """Cria a UI do player VLC."""
        # Área preta + surface nativa do VLC centralizada dentro dela
        self.video_area = _VideoArea(self, self)
        self._layout_principal.addWidget(self.video_area, stretch=1)

        self.video_frame = _VlcRenderFrame(self, self.video_area)
        self.video_frame.setGeometry(0, 0, 640, 360)

        # Barra de controles (tema escuro padrão).
        # É uma janela nativa filha para poder ficar POR CIMA do vídeo na tela cheia.
        self.barra_controles = QWidget(self)
        self.barra_controles.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors, True)
        self.barra_controles.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.barra_controles.setObjectName("barraControles")
        self.barra_controles.setFixedHeight(56)
        self.barra_controles.setStyleSheet(f"""
            QWidget#barraControles {{
                background-color: {FLUENT_BARRA};
                border-top: 1px solid {FLUENT_BORDA};
            }}
        """)
        controles_layout = QHBoxLayout(self.barra_controles)
        controles_layout.setContentsMargins(10, 5, 10, 5)
        controles_layout.setSpacing(8)

        self.btn_play = ToolButton(FluentIcon.PLAY, self)
        self.btn_play.setFixedSize(36, 36)
        self.btn_play.clicked.connect(self._toggle_play)
        controles_layout.addWidget(self.btn_play)

        self.slider_progresso = Slider(Qt.Orientation.Horizontal, self)
        self.slider_progresso.setFixedHeight(20)
        self.slider_progresso.sliderMoved.connect(self._seek)
        controles_layout.addWidget(self.slider_progresso, stretch=1)

        self.lbl_tempo = CaptionLabel("0:00 / 0:00", self)
        self.lbl_tempo.setFixedWidth(110)
        self.lbl_tempo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_tempo.setStyleSheet(f"color: {FLUENT_TEXTO}; background: transparent;")
        controles_layout.addWidget(self.lbl_tempo)

        # Botão de configurações SEMPRE habilitado
        self.btn_settings = ToolButton(FluentIcon.SETTING, self)
        self.btn_settings.setFixedSize(32, 32)
        self.btn_settings.setToolTip(ui('Configurações'))
        self.btn_settings.clicked.connect(self._toggle_settings)
        controles_layout.addWidget(self.btn_settings)

        self.btn_fullscreen = ToolButton(FluentIcon.FULL_SCREEN, self)
        self.btn_fullscreen.setFixedSize(32, 32)
        self.btn_fullscreen.setToolTip(ui('Tela cheia (F)'))
        self.btn_fullscreen.clicked.connect(self._toggle_fullscreen)
        controles_layout.addWidget(self.btn_fullscreen)

        self.btn_mute = ToolButton(FluentIcon.VOLUME, self)
        self.btn_mute.setFixedSize(32, 32)
        self.btn_mute.clicked.connect(self._toggle_mute)
        controles_layout.addWidget(self.btn_mute)

        self.slider_volume = Slider(Qt.Orientation.Horizontal, self)
        self.slider_volume.setFixedWidth(80)
        self.slider_volume.setRange(0, 100)
        self.slider_volume.setValue(100)
        self.slider_volume.valueChanged.connect(self._ajustar_volume)
        controles_layout.addWidget(self.slider_volume)

        self._layout_principal.addWidget(self.barra_controles)

        # Timer para atualizar posição
        self._timer_posicao = QTimer(self)
        self._timer_posicao.setInterval(250)
        self._timer_posicao.timeout.connect(self._atualizar_posicao_vlc)

        # Painel de configurações
        self.settings_panel = SettingsPanel(self)
        self.settings_panel.hide()
        self.settings_panel.set_player(self)
        self.settings_panel.on_opcao_selecionada = self._on_settings_selected
    
    def carregar_video(self, caminho):
        """Carrega um vídeo do disco."""
        self._caminho_video = caminho
        if hasattr(self, "settings_panel"):
            self.settings_panel.hide()

        if not VLC_DISPONIVEL:
            return

        try:
            if not self._vlc_player:
                self._vlc_player = VLC_INSTANCE.media_player_new()
                self._hwnd_conectado = False
                # O VLC não captura mouse/teclado: os eventos ficam com o Qt
                # (atalhos de teclado e controles flutuantes da tela cheia)
                try:
                    self._vlc_player.video_set_mouse_input(False)
                    self._vlc_player.video_set_key_input(False)
                except Exception:
                    pass

            self.video_frame.show()
            QApplication.processEvents()
            self._garantir_hwnd_vlc()

            media = VLC_INSTANCE.media_new(caminho)
            self._vlc_player.set_media(media)
            self._vlc_player.set_rate(1.0)

            if hasattr(self, "settings_panel"):
                self.settings_panel.atualizar_valor("velocidade", "1.0x")

            self._vlc_player.play()
            self.btn_play.setIcon(FluentIcon.PAUSE)
            self._timer_posicao.start()
            self.barra_controles.raise_()

            # Reposiciona o vídeo assim que o tamanho real for conhecido
            self._ultima_razao = None
            self._reposicionar_video()

            QTimer.singleShot(500, self._atualizar_opcoes_legendas)
            QTimer.singleShot(500, self._atualizar_opcoes_audio)
        except Exception as e:
            print(f"[VideoViewer] Erro ao carregar vídeo: {e}")
    
    def _sincronizar_audio_vlc(self):
        if not self._vlc_player:
            return
        try:
            self._vlc_player.audio_set_mute(False)
            vol = int(self.slider_volume.value()) if hasattr(self, "slider_volume") else 100
            self._vlc_player.audio_set_volume(vol)
            if hasattr(self, "btn_mute"):
                self.btn_mute.setIcon(FluentIcon.VOLUME)
        except Exception as e:
            print(f"[VideoViewer] erro ao sincronizar áudio: {e}")
    
    def _garantir_hwnd_vlc(self):
        """Conecta o HWND do VLC ao frame de renderização."""
        if not self._vlc_player:
            return
        if not self.video_frame.isVisible() or self.video_frame.width() <= 10 or self.video_frame.height() <= 10:
            return
        if not self._hwnd_conectado:
            wid = int(self.video_frame.winId())
            if wid:
                if sys.platform.startswith("win"):
                    self._vlc_player.set_hwnd(wid)
                elif sys.platform.startswith("linux"):
                    self._vlc_player.set_xwindow(wid)
                elif sys.platform == "darwin":
                    self._vlc_player.set_nsobject(wid)
                self._hwnd_conectado = True
    
    def _toggle_play(self):
        if self._vlc_player:
            if self._vlc_player.get_state() == vlc.State.Playing:
                self._vlc_player.pause()
                self.btn_play.setIcon(FluentIcon.PLAY)
            else:
                self._vlc_player.play()
                self.btn_play.setIcon(FluentIcon.PAUSE)
    
    def _seek(self, posicao):
        if self._vlc_player:
            self._vlc_player.set_time(int(posicao))
    
    def _atualizar_posicao_vlc(self):
        if not self._vlc_player:
            return
        pos = self._vlc_player.get_time()
        dur = self._vlc_player.get_length()
        if dur > 0:
            self.slider_progresso.setRange(0, dur)
            if not self.slider_progresso.isSliderDown():
                self.slider_progresso.setValue(max(0, pos))
            self.lbl_tempo.setText(f"{self._formatar_tempo(pos)} / {self._formatar_tempo(dur)}")

        # Se a proporção do vídeo mudou (vídeo novo carregado), recentraliza a surface
        razao = self._razao_video()
        if razao != self._ultima_razao:
            self._ultima_razao = razao
            self._reposicionar_video()
            
    def _toggle_mute(self):
        if self._vlc_player:
            self._vlc_player.audio_toggle_mute()
            muted = self._vlc_player.audio_get_mute()
            self.btn_mute.setIcon(FluentIcon.MUTE if muted else FluentIcon.VOLUME)
    
    def _ajustar_volume(self, valor):
        if self._vlc_player:
            self._vlc_player.audio_set_volume(int(valor))
    
    def _toggle_settings(self):
        if not hasattr(self, "settings_panel"):
            return
        if self.settings_panel.isVisible():
            self.settings_panel.hide()
        else:
            self.settings_panel.resetar_para_principal()
            barra_y = self.barra_controles.y()
            painel_x = max(10, min(self.btn_settings.x() - self.settings_panel.width() + 40,
                                   self.width() - self.settings_panel.width() - 10))
            painel_y = max(10, barra_y - self.settings_panel.height() - 8)
            self.settings_panel.move(painel_x, painel_y)
            self.settings_panel.raise_()
            self.settings_panel.show()
    
    def _toggle_fullscreen(self):
        viewer_parent = self.parent()
        while viewer_parent and not hasattr(viewer_parent, "_toggle_tela_cheia"):
            viewer_parent = viewer_parent.parent()
        if viewer_parent:
            viewer_parent._toggle_tela_cheia()
    
    def _atualizar_opcoes_legendas(self):
        if not self._vlc_player or not hasattr(self, "settings_panel"):
            return
        try:
            opcoes = [("Desativada", -1)]
            tracks = self._vlc_player.video_get_spu_description() or []
            for track_id, nome in tracks:
                if track_id is not None and int(track_id) >= 0:
                    nome_str = nome.decode("utf-8", errors="ignore") if isinstance(nome, bytes) else str(nome)
                    opcoes.append((nome_str or f"Legenda {track_id}", int(track_id)))
            opcoes.append(("Carregar arquivo...", "carregar"))
            if "legenda" in self.settings_panel._submenus:
                self.settings_panel._submenus["legenda"].repopular_opcoes(opcoes)
        except Exception as e:
            print(f"[VideoViewer] erro ao atualizar legendas: {e}")
    
    def _atualizar_opcoes_audio(self):
        if not self._vlc_player or not hasattr(self, "settings_panel"):
            return
        try:
            opcoes = []
            tracks = self._vlc_player.audio_get_track_description() or []
            for track_id, nome in tracks:
                if track_id is not None and int(track_id) >= 0:
                    nome_str = nome.decode("utf-8", errors="ignore") if isinstance(nome, bytes) else str(nome)
                    opcoes.append((nome_str or f"Áudio {track_id}", int(track_id)))
            if not opcoes:
                opcoes = [("Padrão", -1)]
            if "audio" in self.settings_panel._submenus:
                self.settings_panel._submenus["audio"].repopular_opcoes(opcoes)
        except Exception as e:
            print(f"[VideoViewer] erro ao atualizar áudio: {e}")
    
    def _on_settings_selected(self, chave, valor, texto):
        if chave == "velocidade":
            self.set_velocidade(float(valor))
        elif chave == "legenda":
            self.set_legenda(valor, texto)
        elif chave == "audio":
            self.set_audio(valor, texto)
        elif chave == "proporcao":
            self.set_proporcao(valor, texto)
    
    def set_velocidade(self, rate):
        if self._vlc_player:
            try:
                rate_f = float(rate)
                self._vlc_player.set_rate(rate_f)
                if hasattr(self, "settings_panel"):
                    self.settings_panel.atualizar_valor("velocidade", f"{rate_f:g}x")
            except Exception as e:
                print(f"[VideoViewer] erro ao definir velocidade: {e}")
    
    def set_legenda(self, indice, texto=None):
        if self._vlc_player:
            try:
                if indice == "carregar":
                    caminho, _ = QFileDialog.getOpenFileName(
                        self, "Carregar legenda", "", "Legendas (*.srt *.ass *.sub *.vtt)"
                    )
                    if caminho:
                        self._vlc_player.video_set_subtitle_file(caminho)
                        self.settings_panel.atualizar_valor("legenda", os.path.basename(caminho))
                else:
                    idx = int(indice)
                    self._vlc_player.video_set_spu(idx)
                    label = "Desativada" if idx < 0 else (texto or f"Faixa {idx}")
                    self.settings_panel.atualizar_valor("legenda", label)
            except Exception as e:
                print(f"[VideoViewer] erro ao definir legenda: {e}")
    
    def set_audio(self, indice, texto=None):
        if self._vlc_player:
            try:
                idx = int(indice)
                if idx >= 0:
                    self._vlc_player.audio_set_track(idx)
                self.settings_panel.atualizar_valor("audio", texto or f"Faixa {idx}")
            except Exception as e:
                print(f"[VideoViewer] erro ao definir áudio: {e}")
    
    def set_proporcao(self, proporcao, texto=None):
        if self._vlc_player:
            try:
                if proporcao == "auto":
                    self._vlc_player.video_set_aspect_ratio(None)
                    self._aspecto_forcado = None
                    self.settings_panel.atualizar_valor("proporcao", "Automática")
                else:
                    self._vlc_player.video_set_aspect_ratio(str(proporcao))
                    self._aspecto_forcado = str(proporcao)
                    self.settings_panel.atualizar_valor("proporcao", texto or str(proporcao))
                self._ultima_razao = None
                self._reposicionar_video()
            except Exception as e:
                print(f"[VideoViewer] erro ao definir proporção: {e}")
    
    def _razao_video(self):
        """Proporção (largura/altura) que o vídeo deve ocupar, ou None se ainda desconhecida."""
        forcado = self._aspecto_forcado
        if forcado:
            try:
                a, b = str(forcado).split(":")
                a, b = float(a), float(b)
                if a > 0 and b > 0:
                    return a / b
            except Exception:
                pass
        if self._vlc_player:
            try:
                larg, alt = self._vlc_player.video_get_size(0)
                if larg and alt and larg > 0 and alt > 0:
                    return larg / alt
            except Exception:
                pass
        return None

    def _reposicionar_video(self):
        """Centraliza a surface do VLC na área preta, na proporção do vídeo (sem bordas brancas)."""
        if not hasattr(self, "video_area") or not hasattr(self, "video_frame"):
            return
        if self._vlc_player is not None:
            self.video_frame.show()
        largura, altura = self.video_area.width(), self.video_area.height()
        if largura <= 0 or altura <= 0:
            return
        razao = self._razao_video()
        if razao:
            if largura / altura > razao:
                h = altura
                w = int(altura * razao)
            else:
                w = largura
                h = int(largura / razao)
        else:
            w, h = largura, altura
        w, h = max(w, 2), max(h, 2)
        self.video_frame.setGeometry((largura - w) // 2, (altura - h) // 2, w, h)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._modo_tela_cheia:
            self._posicionar_overlay()

    def entrar_modo_tela_cheia(self):
        """Tela cheia real: o vídeo ocupa toda a área e os controles viram uma barra
        flutuante que aparece ao mexer o mouse e some sozinha."""
        if not hasattr(self, "barra_controles") or self._modo_tela_cheia:
            return
        from PyQt6.QtGui import QCursor
        self._modo_tela_cheia = True
        self._layout_principal.removeWidget(self.barra_controles)
        self._ultimo_pos_mouse = QCursor.pos()
        self._ultima_atividade = time.monotonic()
        if not hasattr(self, "_timer_overlay"):
            self._timer_overlay = QTimer(self)
            self._timer_overlay.setInterval(150)
            self._timer_overlay.timeout.connect(self._verificar_atividade_mouse)
        self._timer_overlay.start()
        self._posicionar_overlay()
        self.barra_controles.show()
        self.barra_controles.raise_()

    def sair_modo_tela_cheia(self):
        """Volta ao modo janela: a barra de controles retorna ao layout, abaixo do vídeo."""
        if not hasattr(self, "barra_controles") or not self._modo_tela_cheia:
            return
        self._modo_tela_cheia = False
        if hasattr(self, "_timer_overlay"):
            self._timer_overlay.stop()
        self.video_frame.unsetCursor()
        self._layout_principal.addWidget(self.barra_controles)
        self.barra_controles.show()

    def _posicionar_overlay(self):
        altura = self.barra_controles.height()
        self.barra_controles.setGeometry(0, self.height() - altura, self.width(), altura)
        self.barra_controles.raise_()

    def _verificar_atividade_mouse(self):
        if not self._modo_tela_cheia:
            return
        from PyQt6.QtGui import QCursor
        pos = QCursor.pos()
        agora = time.monotonic()
        painel_aberto = hasattr(self, "settings_panel") and self.settings_panel.isVisible()
        if pos != self._ultimo_pos_mouse or painel_aberto or self.slider_progresso.isSliderDown():
            self._ultimo_pos_mouse = pos
            self._ultima_atividade = agora
            self._mostrar_controles_overlay()
        elif agora - self._ultima_atividade > 2.5:
            self._ocultar_controles_overlay()

    def _mostrar_controles_overlay(self):
        self.video_frame.unsetCursor()
        if not self.barra_controles.isVisible():
            self._posicionar_overlay()
            self.barra_controles.show()
            self.barra_controles.raise_()

    def _ocultar_controles_overlay(self):
        if self.barra_controles.isVisible():
            self.barra_controles.hide()
        self.video_frame.setCursor(Qt.CursorShape.BlankCursor)
    
    def _formatar_tempo(self, ms):
        try:
            segundos = max(0, int(ms) // 1000)
            horas = segundos // 3600
            minutos = (segundos % 3600) // 60
            segs = segundos % 60
            if horas > 0:
                return f"{horas}:{minutos:02d}:{segs:02d}"
            return f"{minutos}:{segs:02d}"
        except Exception:
            return "0:00"
    
    def parar(self):
        if hasattr(self, "settings_panel"):
            self.settings_panel.hide()
        if self._vlc_player:
            self._timer_posicao.stop()
            try:
                self._vlc_player.stop()
            except Exception:
                pass
    
    def liberar_player(self):
        """Encerra o vídeo de verdade: para a reprodução (e o áudio) e libera o player do VLC."""
        if hasattr(self, "settings_panel"):
            self.settings_panel.hide()
        if hasattr(self, "_timer_posicao"):
            self._timer_posicao.stop()

        if hasattr(self, "video_frame"):
            self.video_frame.hide()
        player = self._vlc_player
        self._vlc_player = None
        self._hwnd_conectado = False
        self._ultima_razao = None
        self._caminho_video = None

        if hasattr(self, "btn_play"):
            self.btn_play.setIcon(FluentIcon.PLAY)
        if hasattr(self, "slider_progresso"):
            self.slider_progresso.setValue(0)
        if hasattr(self, "lbl_tempo"):
            self.lbl_tempo.setText("0:00 / 0:00")

        if player is not None:
            def _encerrar(p=player):
                try:
                    p.stop()
                except Exception:
                    pass
                try:
                    p.release()
                except Exception:
                    pass
            threading.Thread(target=_encerrar, daemon=True).start()
    
    def closeEvent(self, event):
        self.parar()
        super().closeEvent(event)

class MediaViewerInterface(QWidget):
    """Visualizador completo de foto e vídeo dentro da janela principal."""

    MARGEM_INFERIOR_STATUS = 26  # altura da barra_status_rodape no modo janela

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_app = parent
        self.setObjectName("mediaViewerInterface")
        self.setStyleSheet(f"QWidget#mediaViewerInterface {{ background-color: {FLUENT_FUNDO}; }}")

        self._caminho_atual = None
        self._tipo_atual = None
        self._pasta_origem = None
        self._lista_arquivos = []
        self._lista_galeria = []
        self._indice_atual = 0
        self._slideshow_timer = None
        self._tela_cheia = False

        self._layout_raiz = QVBoxLayout(self)
        # Deixa margem inferior de 26px para a barra de status no modo janela
        self._layout_raiz.setContentsMargins(0, 0, 0, self.MARGEM_INFERIOR_STATUS)
        self._layout_raiz.setSpacing(0)

        # Barra de ferramentas superior (tema escuro padrão)
        self.barra_ferramentas = QWidget(self)
        self.barra_ferramentas.setObjectName("barraFerramentas")
        self.barra_ferramentas.setFixedHeight(48)
        self.barra_ferramentas.setStyleSheet(f"""
            QWidget#barraFerramentas {{
                background-color: {FLUENT_BARRA};
                border-bottom: 1px solid {FLUENT_BORDA};
            }}
        """)
        ferramentas_layout = QHBoxLayout(self.barra_ferramentas)
        ferramentas_layout.setContentsMargins(10, 5, 10, 5)
        ferramentas_layout.setSpacing(8)

        self.btn_voltar = ToolButton(FluentIcon.LEFT_ARROW, self)
        self.btn_voltar.setFixedSize(36, 36)
        self.btn_voltar.setToolTip(ui('Voltar (Esc)'))
        self.btn_voltar.clicked.connect(self._voltar)
        ferramentas_layout.addWidget(self.btn_voltar)

        ferramentas_layout.addSpacing(20)

        self.lbl_contador = BodyLabel("", self)
        self.lbl_contador.setStyleSheet(f"color: {FLUENT_TEXTO}; background: transparent;")
        ferramentas_layout.addWidget(self.lbl_contador)

        ferramentas_layout.addStretch()

        self.lbl_nome = BodyLabel("", self)
        self.lbl_nome.setStyleSheet(f"color: {FLUENT_TEXTO_SUAVE}; background: transparent;")
        ferramentas_layout.addWidget(self.lbl_nome)

        ferramentas_layout.addStretch()

        # Botões de controle (foto)
        self.btn_zoom_in = ToolButton(FluentIcon.ZOOM_IN, self)
        self.btn_zoom_in.setFixedSize(32, 32)
        self.btn_zoom_in.setToolTip("Zoom in (+)")
        self.btn_zoom_in.clicked.connect(self._zoom_in)
        ferramentas_layout.addWidget(self.btn_zoom_in)

        self.btn_zoom_out = ToolButton(FluentIcon.ZOOM_OUT, self)
        self.btn_zoom_out.setFixedSize(32, 32)
        self.btn_zoom_out.setToolTip("Zoom out (-)")
        self.btn_zoom_out.clicked.connect(self._zoom_out)
        ferramentas_layout.addWidget(self.btn_zoom_out)

        self.btn_rotacionar = ToolButton(FluentIcon.ROTATE, self)
        self.btn_rotacionar.setFixedSize(32, 32)
        self.btn_rotacionar.setToolTip(ui('Rotacionar 90°'))
        self.btn_rotacionar.clicked.connect(self._rotacionar)
        ferramentas_layout.addWidget(self.btn_rotacionar)

        self.btn_anterior = ToolButton(FluentIcon.CARE_LEFT_SOLID, self)
        self.btn_anterior.setFixedSize(36, 36)
        self.btn_anterior.setToolTip(ui('Anterior (←)'))
        self.btn_anterior.clicked.connect(self._anterior)
        ferramentas_layout.addWidget(self.btn_anterior)

        self.btn_proximo = ToolButton(FluentIcon.CARE_RIGHT_SOLID, self)
        self.btn_proximo.setFixedSize(36, 36)
        self.btn_proximo.setToolTip(ui('Próximo (→)'))
        self.btn_proximo.clicked.connect(self._proximo)
        ferramentas_layout.addWidget(self.btn_proximo)

        self._layout_raiz.addWidget(self.barra_ferramentas)

        # Corpo: galeria de miniaturas (esquerda) + mídia aberta (resto da janela)
        corpo = QHBoxLayout()
        corpo.setContentsMargins(0, 0, 0, 0)
        corpo.setSpacing(0)

        self.galeria = GaleriaMidias(self)
        self.galeria.midia_selecionada.connect(self._abrir_por_indice)
        corpo.addWidget(self.galeria)

        # Stacked widget para alternar entre photo e video
        self.stacked = QStackedWidget(self)
        self.stacked.setStyleSheet(f"background-color: {FLUENT_FUNDO};")

        self.photo_viewer = PhotoViewer(self)
        self.photo_viewer.zoom_alterado.connect(self._ao_zoom_alterado)
        self.stacked.addWidget(self.photo_viewer)

        self.video_viewer = VideoViewer(self)
        self.stacked.addWidget(self.video_viewer)

        corpo.addWidget(self.stacked, stretch=1)
        self._layout_raiz.addLayout(corpo, stretch=1)

        # Atalhos de teclado
        QShortcut(QKeySequence("Esc"), self, activated=self._on_esc_pressionado)
        QShortcut(QKeySequence("Left"), self, activated=self._anterior)
        QShortcut(QKeySequence("Right"), self, activated=self._proximo)
        QShortcut(QKeySequence("Space"), self, activated=self._toggle_play_video)
        QShortcut(QKeySequence("F"), self, activated=self._toggle_tela_cheia)
        QShortcut(QKeySequence("+"), self, activated=self._zoom_in)
        QShortcut(QKeySequence("-"), self, activated=self._zoom_out)
        QShortcut(QKeySequence("C"), self, activated=self._toggle_legenda)
        QShortcut(QKeySequence("<"), self, activated=self._diminuir_velocidade)
        QShortcut(QKeySequence(">"), self, activated=self._aumentar_velocidade)

    def _on_esc_pressionado(self):
        """Se estiver em tela cheia, apenas sai da tela cheia; se já estiver na janela, volta."""
        if self._tela_cheia:
            self._sair_tela_cheia()
        else:
            self._voltar()

    def abrir_midia(self, caminho, tipo, pasta_origem=None):
        """Abre uma mídia (foto ou vídeo) no visualizador."""
        self._caminho_atual = caminho
        self._tipo_atual = tipo
        self._pasta_origem = pasta_origem or os.path.dirname(caminho)

        self._carregar_lista_arquivos()

        try:
            self._indice_atual = self._lista_arquivos.index(caminho)
        except ValueError:
            self._indice_atual = 0

        if not self._tela_cheia:
            self._layout_raiz.setContentsMargins(0, 0, 0, self.MARGEM_INFERIOR_STATUS)

        # Galeria: só recria as miniaturas quando a lista de arquivos mudou
        if self._lista_arquivos != self._lista_galeria:
            self._lista_galeria = list(self._lista_arquivos)
            self.galeria.popular(self._lista_arquivos, self._indice_atual)
        self.galeria.definir_atual(self._indice_atual)
        self.galeria.setVisible(not self._tela_cheia)

        # Mostra a página antes de carregar o vídeo para garantir HWND visível
        if self.parent_app:
            self.parent_app.switchTo(self)
            if not self._tela_cheia and hasattr(self.parent_app, "_posicionar_barra_status"):
                self.parent_app._posicionar_barra_status()

        if tipo == "foto":
            self.video_viewer.parar()
            self.stacked.setCurrentWidget(self.photo_viewer)
            self.photo_viewer.carregar_imagem(caminho)
            self.btn_zoom_in.setVisible(True)
            self.btn_zoom_out.setVisible(True)
            self.btn_rotacionar.setVisible(True)
        else:
            self.stacked.setCurrentWidget(self.video_viewer)
            self.video_viewer.carregar_video(caminho)
            self.btn_zoom_in.setVisible(False)
            self.btn_zoom_out.setVisible(False)
            self.btn_rotacionar.setVisible(False)

        self._atualizar_info()

    def _atualizar_info(self):
        total = len(self._lista_arquivos)
        atual = self._indice_atual + 1 if total > 0 else 0
        self.lbl_contador.setText(f"{atual} de {total}")
        self.lbl_nome.setText(os.path.basename(self._caminho_atual or ""))

        # Barra de status: nome | posição | zoom (só fotos) | resolução | tamanho | data
        if self.parent_app and hasattr(self.parent_app, "mostrar_info_arquivo") and self._caminho_atual:
            zoom = self.photo_viewer.zoom_percentual() if self._tipo_atual == "foto" else None
            self.parent_app.mostrar_info_arquivo(self._caminho_atual, atual, total, zoom)

    def _carregar_lista_arquivos(self):
        self._lista_arquivos = []
        try:
            ext_foto = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
            ext_video = {".mp4", ".mkv", ".avi", ".mov", ".webm"}
            ext_validas = ext_foto | ext_video

            for nome in os.listdir(self._pasta_origem):
                caminho_completo = os.path.join(self._pasta_origem, nome)
                if os.path.isfile(caminho_completo):
                    ext = os.path.splitext(nome)[1].lower()
                    if ext in ext_validas:
                        self._lista_arquivos.append(caminho_completo)

            self._lista_arquivos.sort(key=lambda x: os.path.basename(x).lower())
        except Exception as e:
            print(f"[MediaViewer] erro ao carregar lista: {e}")

    def _abrir_por_indice(self, indice):
        """Abre a mídia que o usuário clicou na galeria."""
        if not (0 <= indice < len(self._lista_arquivos)):
            return
        self._indice_atual = indice
        novo_caminho = self._lista_arquivos[indice]
        ext = os.path.splitext(novo_caminho)[1].lower()
        ext_foto = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
        novo_tipo = "foto" if ext in ext_foto else "video"
        self.abrir_midia(novo_caminho, novo_tipo, self._pasta_origem)

    def _ao_zoom_alterado(self, percentual):
        """O zoom da foto mudou: atualiza o valor mostrado na barra de status."""
        if self._tipo_atual == "foto" and self.parent_app and hasattr(self.parent_app, "atualizar_zoom_info"):
            self.parent_app.atualizar_zoom_info(percentual)

    def _voltar(self):
        """Volta para a biblioteca ou dashboard, encerrando a mídia aberta."""
        pasta = self._pasta_origem
        self.encerrar_midia()

        if self.parent_app:
            try:
                bib = self.parent_app.biblioteca_interface
                bib.pasta_atual = pasta
                bib._carregar_pasta(pasta)
                self.parent_app.switchTo(bib)
            except Exception:
                self.parent_app.switchTo(self.parent_app.dashboard_interface)

    def encerrar_midia(self):
        """Encerra de verdade o que estava aberto: vídeo (e áudio), imagem, galeria e slideshow.
        Também é chamada pela janela principal sempre que a tela troca para outra página."""
        if self._caminho_atual is None and self._tipo_atual is None:
            return
        self._parar_slideshow()
        try:
            self.video_viewer.liberar_player()
        except Exception as e:
            print(f"[MediaViewer] erro ao liberar o player: {e}")
        try:
            self.photo_viewer.limpar()
        except Exception as e:
            print(f"[MediaViewer] erro ao limpar a imagem: {e}")
        try:
            self.galeria.limpar()
        except Exception as e:
            print(f"[MediaViewer] erro ao limpar a galeria: {e}")
        if self._tela_cheia:
            self._sair_tela_cheia()
        if self.parent_app and hasattr(self.parent_app, "limpar_info_arquivo"):
            self.parent_app.limpar_info_arquivo()
        self._caminho_atual = None
        self._tipo_atual = None
        self._lista_arquivos = []
        self._lista_galeria = []

    def _anterior(self):
        if not self._lista_arquivos:
            return
        self._indice_atual = (self._indice_atual - 1) % len(self._lista_arquivos)
        novo_caminho = self._lista_arquivos[self._indice_atual]
        ext = os.path.splitext(novo_caminho)[1].lower()
        ext_foto = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
        novo_tipo = "foto" if ext in ext_foto else "video"
        self.abrir_midia(novo_caminho, novo_tipo, self._pasta_origem)

    def _proximo(self):
        if not self._lista_arquivos:
            return
        self._indice_atual = (self._indice_atual + 1) % len(self._lista_arquivos)
        novo_caminho = self._lista_arquivos[self._indice_atual]
        ext = os.path.splitext(novo_caminho)[1].lower()
        ext_foto = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
        novo_tipo = "foto" if ext in ext_foto else "video"
        self.abrir_midia(novo_caminho, novo_tipo, self._pasta_origem)

    def _zoom_in(self):
        if self._tipo_atual == "foto":
            self.photo_viewer.zoom_in()

    def _zoom_out(self):
        if self._tipo_atual == "foto":
            self.photo_viewer.zoom_out()

    def _rotacionar(self):
        if self._tipo_atual == "foto":
            self.photo_viewer.rotacionar()

    def _toggle_play_video(self):
        if self._tipo_atual == "video":
            self.video_viewer._toggle_play()

    def _toggle_slideshow(self):
        if self._tipo_atual != "foto":
            return
        if self._slideshow_timer and self._slideshow_timer.isActive():
            self._parar_slideshow()
        else:
            self._iniciar_slideshow()

    def _iniciar_slideshow(self):
        if self._tipo_atual != "foto":
            return
        self._parar_slideshow()
        intervalo_seg = 5
        if self.parent_app and hasattr(self.parent_app, "config"):
            try:
                intervalo_seg = max(1, int(self.parent_app.config.get("intervalo_slideshow_seg", 5)))
            except (TypeError, ValueError):
                intervalo_seg = 5

        self._slideshow_timer = QTimer(self)
        self._slideshow_timer.timeout.connect(self._proximo)
        self._slideshow_timer.start(intervalo_seg * 1000)

    def _parar_slideshow(self):
        if self._slideshow_timer:
            try:
                self._slideshow_timer.stop()
                self._slideshow_timer.timeout.disconnect(self._proximo)
            except Exception:
                pass
            self._slideshow_timer.deleteLater()
            self._slideshow_timer = None

    def _entrar_tela_cheia(self):
        if self._tela_cheia:
            return
        self._tela_cheia = True
        self._layout_raiz.setContentsMargins(0, 0, 0, 0)
        self.barra_ferramentas.hide()
        self.galeria.hide()
        if self._tipo_atual == "video" and hasattr(self.video_viewer, "entrar_modo_tela_cheia"):
            self.video_viewer.entrar_modo_tela_cheia()
        if hasattr(self.video_viewer, "btn_fullscreen"):
            self.video_viewer.btn_fullscreen.setIcon(FluentIcon.BACK_TO_WINDOW)
        if self.parent_app:
            try:
                self.parent_app.navigationInterface.hide()
                self.parent_app.titleBar.hide()
                if hasattr(self.parent_app, "barra_status_rodape"):
                    self.parent_app.barra_status_rodape.hide()
                # Remove a faixa superior (48px) reservada para a barra de título
                layout_conteudo = getattr(self.parent_app, "widgetLayout", None)
                if layout_conteudo is not None:
                    self._margens_widget_layout = layout_conteudo.contentsMargins()
                    layout_conteudo.setContentsMargins(0, 0, 0, 0)
                self.parent_app.showFullScreen()
            except Exception as e:
                print(f"[MediaViewer] erro ao entrar em tela cheia: {e}")

    def _sair_tela_cheia(self):
        if not self._tela_cheia:
            return
        self._tela_cheia = False
        self._layout_raiz.setContentsMargins(0, 0, 0, self.MARGEM_INFERIOR_STATUS)
        self.barra_ferramentas.show()
        self.galeria.show()
        if hasattr(self.video_viewer, "sair_modo_tela_cheia"):
            self.video_viewer.sair_modo_tela_cheia()
        if hasattr(self.video_viewer, "btn_fullscreen"):
            self.video_viewer.btn_fullscreen.setIcon(FluentIcon.FULL_SCREEN)
        if self.parent_app:
            try:
                layout_conteudo = getattr(self.parent_app, "widgetLayout", None)
                margens = getattr(self, "_margens_widget_layout", None)
                if layout_conteudo is not None and margens is not None:
                    layout_conteudo.setContentsMargins(margens)
                self.parent_app.showNormal()
                self.parent_app.navigationInterface.show()
                self.parent_app.titleBar.show()
                if hasattr(self.parent_app, "_posicionar_barra_status"):
                    QTimer.singleShot(50, self.parent_app._posicionar_barra_status)
            except Exception as e:
                print(f"[MediaViewer] erro ao sair da tela cheia: {e}")

    def _toggle_tela_cheia(self):
        """Alterna tela cheia real na janela do programa."""
        if self._tela_cheia:
            self._sair_tela_cheia()
        else:
            self._entrar_tela_cheia()

    def _toggle_legenda(self):
        if self._tipo_atual == "video" and hasattr(self.video_viewer, "set_legenda"):
            self.video_viewer.set_legenda(-1)

    def _diminuir_velocidade(self):
        if self._tipo_atual == "video" and hasattr(self.video_viewer, "set_velocidade"):
            velocidades = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
            atual = (
                self.video_viewer._vlc_player.get_rate()
                if (self.video_viewer._usando_vlc and self.video_viewer._vlc_player)
                else 1.0
            )
            idx = min(range(len(velocidades)), key=lambda i: abs(velocidades[i] - atual))
            if idx > 0:
                self.video_viewer.set_velocidade(velocidades[idx - 1])

    def _aumentar_velocidade(self):
        if self._tipo_atual == "video" and hasattr(self.video_viewer, "set_velocidade"):
            velocidades = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
            atual = (
                self.video_viewer._vlc_player.get_rate()
                if (self.video_viewer._usando_vlc and self.video_viewer._vlc_player)
                else 1.0
            )
            idx = min(range(len(velocidades)), key=lambda i: abs(velocidades[i] - atual))
            if idx < len(velocidades) - 1:
                self.video_viewer.set_velocidade(velocidades[idx + 1])

# ==============================================================================
# 9. JANELA PRINCIPAL DO APLICATIVO (FluentWindow)
# ==============================================================================
class GuidoApp(FluentWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Guido Downloader - v{VERSAO}")
        self.resize(1100, 750)
        self.setMinimumSize(950, 650)
        
        # Inicialização de ambiente e estado
        criar_estrutura()
        self.logger, self.caminho_log = configurar_logger()
        self.config = carregar_config()
        self.mostrar_ocultos_global = self.config.get("mostrar_ocultos_global", False)
        self.mostrar_ocultos_local = False
        self.ultimo_clipboard = ""
        self.monitorar_clipboard = bool(self.config.get("monitorar_clipboard", True))
        self.clipboard_item = None
        
        # Telas da navegação lateral
        self.dashboard_interface = DashboardInterface(self)
        self.downloads_interface = DownloadsInterface(self)
        self.biblioteca_interface = BibliotecaInterface(self)
        self.pesquisa_interface = PesquisaInterface(self)
        self.lixeira_interface = LixeiraInterface(self)
        self.media_viewer_interface = MediaViewerInterface(self)

        self.addSubInterface(self.dashboard_interface, FluentIcon.HOME, "Dashboard", NavigationItemPosition.TOP)
        self.addSubInterface(self.downloads_interface, FluentIcon.DOWNLOAD, ui('Downloads'), NavigationItemPosition.TOP)
        self.addSubInterface(self.biblioteca_interface, FluentIcon.FOLDER, ui('Biblioteca'), NavigationItemPosition.TOP)
        self.addSubInterface(self.pesquisa_interface, FluentIcon.SEARCH, ui('Pesquisa'), NavigationItemPosition.TOP)
        self.navigationInterface.addItem(routeKey="preferencias", icon=FluentIcon.SETTING,
            text=ui("Preferências"), onClick=self.abrir_preferencias,
            selectable=False, position=NavigationItemPosition.BOTTOM)
        self.addSubInterface(self.lixeira_interface, FluentIcon.DELETE, ui('Lixeira'), NavigationItemPosition.BOTTOM)

        # Visualizador de mídia registrado após o Dashboard, mas oculto na navegação lateral
        self.addSubInterface(
            self.media_viewer_interface,
            FluentIcon.PLAY,
            ui('Visualizador'),
            NavigationItemPosition.BOTTOM
        )
        try:
            nav_item = self.navigationInterface.widget(self.media_viewer_interface.objectName())
            if nav_item is not None:
                nav_item.setVisible(False)
        except Exception:
            pass

        # Garante que a tela inicial seja sempre o Dashboard
        self.switchTo(self.dashboard_interface)
        
        # Barra superior (TitleBar): Busca rápida, Preferências e Sobre
        self.container_titlebar = QWidget(self)
        layout_container = QHBoxLayout(self.container_titlebar)
        layout_container.setContentsMargins(0, 0, 10, 0)
        layout_container.setSpacing(4)
        layout_container.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        self.entry_busca = LineEdit(self.container_titlebar)
        self.entry_busca.setPlaceholderText(ui('Buscar na biblioteca...'))
        self.entry_busca.setFixedWidth(240)
        self.entry_busca.setFixedHeight(30)
        self.entry_busca.setVisible(False)
        self.entry_busca.returnPressed.connect(self._executar_busca)
        QShortcut(QKeySequence("Esc"), self.entry_busca, activated=self._retrair_busca)
        layout_container.addWidget(self.entry_busca)
        
        self.btn_busca = TransparentToolButton(FluentIcon.SEARCH, self.container_titlebar)
        self.btn_busca.setFixedSize(32, 32)
        self.btn_busca.setToolTip(ui('Buscar'))
        self.btn_busca.clicked.connect(self._toggle_busca)
        layout_container.addWidget(self.btn_busca)
        
        try:
            layout = self.titleBar.hBoxLayout
            idx_insercao = -1
            for i in range(layout.count()):
                item = layout.itemAt(i)
                if item and item.widget():
                    obj_name = item.widget().objectName().lower()
                    if 'min' in obj_name or 'max' in obj_name or 'close' in obj_name:
                        idx_insercao = i
                        break
            if idx_insercao == -1:
                idx_insercao = layout.count() - 1
            layout.insertWidget(idx_insercao, self.container_titlebar)
        except Exception as e:
            print(f"[AVISO] Não foi possível adicionar botões na titleBar: {e}")
        
        # Barra de status discreta e responsiva à guia lateral
        self._construir_barra_status_inferior()
        self._iniciar_monitor_clipboard()

    def _construir_barra_status_inferior(self):
        self.barra_status_rodape = QWidget(self)
        self.barra_status_rodape.setObjectName("barraStatusRodape")
        self.barra_status_rodape.setFixedHeight(26)
        self.barra_status_rodape.setVisible(False)
        self.barra_status_rodape.setStyleSheet(f"""
            QWidget#barraStatusRodape {{
                background-color: {FLUENT_BARRA};
                border-top: 1px solid {FLUENT_BORDA};
            }}
        """)
        lay = QHBoxLayout(self.barra_status_rodape)
        lay.setContentsMargins(16, 2, 16, 2)
        lay.setSpacing(10)

        # Informações do arquivo selecionado / aberto (esquerda)
        self.lbl_info_arquivo = CaptionLabel("", self.barra_status_rodape)
        self.lbl_info_arquivo.setStyleSheet(f"color: {FLUENT_TEXTO}; background: transparent; border: none;")
        lay.addWidget(self.lbl_info_arquivo, stretch=1)

        # Mensagens do sistema (direita)
        self.lbl_status_sistema = CaptionLabel(ui('Sistema pronto'), self.barra_status_rodape)
        self.lbl_status_sistema.setStyleSheet(f"color: {FLUENT_TEXTO_SUAVE}; background: transparent; border: none;")
        self.lbl_status_sistema.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self.lbl_status_sistema)

        self.barra_status_progresso = ProgressBar(self.barra_status_rodape)
        self.barra_status_progresso.setFixedWidth(130)
        self.barra_status_progresso.setFixedHeight(6)
        self.barra_status_progresso.setVisible(False)
        lay.addWidget(self.barra_status_progresso)

        if hasattr(self, "navigationInterface") and self.navigationInterface is not None:
            self.navigationInterface.installEventFilter(self)
    def _posicionar_barra_status(self):
        if not hasattr(self, "barra_status_rodape") or not self.isVisible():
            return
        viewer = getattr(self, "media_viewer_interface", None)
        if viewer is not None and getattr(viewer, "_tela_cheia", False):
            self.barra_status_rodape.hide()
            return
        h = self.barra_status_rodape.height()
        if self.height() <= h or self.width() <= 0:
            return
        x = self._largura_guia_lateral()
        largura = max(0, self.width() - x)
        y = self.height() - h
        self.barra_status_rodape.setGeometry(x, y, largura, h)
        if not self.barra_status_rodape.isVisible():
            self.barra_status_rodape.setVisible(True)
        self.barra_status_rodape.raise_()

    def eventFilter(self, obj, event):
        if hasattr(self, "navigationInterface") and obj is self.navigationInterface:
            if event.type() in (event.Type.Resize, event.Type.Move, event.Type.Show, event.Type.Hide):
                self._posicionar_barra_status()
        return super().eventFilter(obj, event)

    def _largura_guia_lateral(self):
        nav = getattr(self, "navigationInterface", None)
        if nav is not None and nav.isVisible():
            return max(0, nav.width())
        return 0


    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._posicionar_barra_status()

    def showEvent(self, event):
        super().showEvent(event)
        self._posicionar_barra_status()

    def set_status_sistema(self, mensagem: str, progresso=None):
        """Atualiza o texto e, opcionalmente, o progresso da barra inferior (lado direito)."""
        def _aplicar():
            if not hasattr(self, "lbl_status_sistema"):
                return
            texto = mensagem or "Sistema pronto"
            if len(texto) > 70:
                texto = texto[:67] + "…"
            self.lbl_status_sistema.setText(texto)
            if progresso is None:
                self.barra_status_progresso.setVisible(False)
            else:
                self.barra_status_progresso.setVisible(True)
                self.barra_status_progresso.setValue(max(0, min(100, int(progresso))))
            self._posicionar_barra_status()

        if QThread.currentThread() == self.thread():
            _aplicar()
        else:
            QTimer.singleShot(0, _aplicar)

    def mostrar_info_arquivo(self, caminho, posicao=None, total=None, zoom=None):
        """Mostra na barra de status as informações do arquivo."""
        self._info_arquivo = {"caminho": caminho, "posicao": posicao, "total": total, "zoom": zoom}
        self._renderizar_info_arquivo()

    def atualizar_zoom_info(self, zoom):
        """Atualiza só o valor do zoom (foto aberta no visualizador)."""
        info = getattr(self, "_info_arquivo", None)
        if not info:
            return
        info["zoom"] = zoom
        self._renderizar_info_arquivo()

    def limpar_info_arquivo(self):
        self._info_arquivo = None
        if hasattr(self, "lbl_info_arquivo"):
            self.lbl_info_arquivo.setText("")

    def _renderizar_info_arquivo(self):
        info = getattr(self, "_info_arquivo", None)
        if not info or not hasattr(self, "lbl_info_arquivo"):
            return
        caminho = info["caminho"]
        partes = [os.path.basename(caminho)]

        if info.get("posicao") and info.get("total"):
            partes.append(f"{info['posicao']}/{info['total']} arquivo(s)")
        if info.get("zoom") is not None:
            partes.append(f"{info['zoom']:.2f}%")

        # Resolução: imagens pelo cabeçalho do arquivo; vídeos pelo ffmpeg (em segundo plano)
        ext = os.path.splitext(caminho)[1].lower()
        resolucao = ""
        if ext in {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}:
            try:
                from PyQt6.QtGui import QImageReader
                tamanho_img = QImageReader(caminho).size()
                if tamanho_img.isValid():
                    resolucao = f"{tamanho_img.width()}×{tamanho_img.height()}"
            except Exception:
                resolucao = ""
        else:
            resolucao = _CACHE_RESOLUCAO_VIDEO.get(caminho)
            if resolucao is None:
                self._buscar_resolucao_video(caminho)
                resolucao = "…"
        if resolucao:
            partes.append(resolucao)

        try:
            st = os.stat(caminho)
            partes.append(formatar_tamanho_arquivo(st.st_size))
            partes.append(datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y %H:%M:%S"))
        except OSError:
            pass

        self.lbl_info_arquivo.setText("   |   ".join(partes))

    def _buscar_resolucao_video(self, caminho):
        atual = getattr(self, "_worker_resolucao", None)
        if atual is not None and atual.isRunning():
            self._resolucao_pendente = caminho   # só o pedido mais recente importa
            return
        worker = ResolucaoVideoWorker(caminho, parent=self)
        worker.pronto.connect(self._ao_resolucao_pronta)
        worker.finished.connect(self._processar_pendente_resolucao)
        self._worker_resolucao = worker
        worker.start()

    def _ao_resolucao_pronta(self, caminho, texto):
        _CACHE_RESOLUCAO_VIDEO[caminho] = texto or "—"
        info = getattr(self, "_info_arquivo", None)
        if info and info["caminho"] == caminho:
            self._renderizar_info_arquivo()

    def _processar_pendente_resolucao(self):
        pendente = getattr(self, "_resolucao_pendente", None)
        self._resolucao_pendente = None
        if pendente and pendente not in _CACHE_RESOLUCAO_VIDEO:
            self._buscar_resolucao_video(pendente)

    def _iniciar_monitor_clipboard(self):
        """Inicia/encerra a leitura do clipboard sem criar threads duplicadas."""
        if not hasattr(self, "_clipboard_stop_event"):
            self._clipboard_stop_event = threading.Event()
            self._clipboard_thread = None
        if not self.monitorar_clipboard:
            self._clipboard_stop_event.set()
            return
        if self._clipboard_thread is not None and self._clipboard_thread.is_alive():
            self._clipboard_stop_event.clear()
            return
        self._clipboard_stop_event.clear()

        def loop_monitor():
            while not self._clipboard_stop_event.wait(1.25):
                try:
                    texto = pyperclip.paste().strip()
                    if texto and (texto.startswith(("http://", "https://")) or texto.lower().startswith("magnet:?")):
                        if texto != self.ultimo_clipboard:
                            self.ultimo_clipboard = texto
                except Exception:
                    # Clipboard indisponível não deve interromper o aplicativo.
                    continue

        self._clipboard_thread = threading.Thread(
            target=loop_monitor, name="GuidoClipboardMonitor", daemon=True
        )
        self._clipboard_thread.start()

    def _toggle_busca(self):
        if self.entry_busca.isVisible():
            if self.entry_busca.text().strip():
                self._executar_busca()
            else:
                self._retrair_busca()
        else:
            self.entry_busca.setVisible(True)
            self.entry_busca.setFocus()

    def _retrair_busca(self):
        self.entry_busca.clear()
        self.entry_busca.setVisible(False)

    def _executar_busca(self):
        termo = self.entry_busca.text().strip()
        if not termo:
            return
        self.biblioteca_interface.aplicar_busca(termo)
        try:
            self.switchTo(self.biblioteca_interface)
        except Exception:
            pass

    def abrir_preferencias(self):
        try:
            dialog = PreferenciasDialog(self)
            if dialog.exec():
                dialog.salvar()
        except Exception as e:
            self.logger.exception("Erro ao abrir/salvar Preferências")
            InfoBar.error(
                title="Erro nas Preferências", content=str(e)[:200],
                parent=self, position=InfoBarPosition.BOTTOM, duration=5000
            )

    def abrir_sobre(self):
        SobreDialog(self).exec()

    def atualizar_aparencia(self):
        antigo = _UI_LANGUAGE
        cores_antigas = {k: globals()[k] for k in _DARK_PALETTE}
        widgets = [self] + self.findChildren(QWidget)
        estilos = {id(w): w.styleSheet() for w in widgets}
        configurar_aparencia(self.config)
        novo = _UI_LANGUAGE
        pares = {}
        for pt, (en, es) in _UI_CATALOG.items():
            pares.setdefault({"pt": pt, "en": en, "es": es}[antigo], ui(pt))
        for chave in TRADUCOES["pt"]:
            pares.setdefault(t(chave, {"idioma": antigo}), t(chave, self.config))
        cores = {v: globals()[k] for k, v in cores_antigas.items() if v != globals()[k]}
        for w in [self] + self.findChildren(QWidget):
            try:
                if not isinstance(w, (LineEdit, TextEdit)) and hasattr(w, "text") and hasattr(w, "setText"):
                    texto = w.text()
                    if isinstance(texto, str) and texto in pares and pares[texto] != texto:
                        w.setText(pares[texto])
                for getter, setter in (("toolTip", "setToolTip"), ("placeholderText", "setPlaceholderText")):
                    if hasattr(w, getter) and hasattr(w, setter):
                        texto = getattr(w, getter)()
                        if texto in pares and pares[texto] != texto:
                            getattr(w, setter)(pares[texto])
                if cores:
                    css = estilos[id(w)]
                    def trocar(m):
                        prop, cor = m.group(1), m.group(2).lower()
                        if prop.lower() == "color":
                            mapa = {"#172033": FLUENT_TEXTO, "#1e293b": FLUENT_TEXTO, "#475569": FLUENT_TEXTO_SUAVE, "#64748b": FLUENT_TEXTO_SUAVE} if isDarkTheme() else {"#ffffff": FLUENT_TEXTO, "#f8fafc": FLUENT_TEXTO, "#94a3b8": FLUENT_TEXTO_SUAVE, "#a8a8a8": FLUENT_TEXTO_SUAVE}
                            return prop + ": " + mapa.get(cor, cor)
                        return prop + ": " + cores.get(cor, cor)
                    # Fluent widgets manage their own theme styles. Only transform
                    # explicit app styles, not generated multi-selector QSS.
                    if css and ("{" not in css or not type(w).__module__.startswith("qfluentwidgets")):
                        atualizado = re.sub(r"(?<![\w-])([\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\b", trocar, css)
                        if atualizado != css:
                            w.setStyleSheet(atualizado)
                    secundaria = w.property("guido_texto_secundario")
                    if secundaria is not None:
                        aplicar_tema_label(w, bool(secundaria))
                    if isinstance(w, (TitleLabel, SubtitleLabel, BodyLabel, StrongBodyLabel, CaptionLabel)) and hasattr(w, "setTextColor"):
                        w.setTextColor(QColor("#172033"), QColor("#f8fafc"))
                        if secundaria is not None:
                            aplicar_tema_label(w, bool(secundaria))
                    w.style().unpolish(w)
                    w.style().polish(w)
                    w.update()
            except (RuntimeError, TypeError, AttributeError):
                continue
        for pagina, texto in ((self.downloads_interface, "Downloads"), (self.biblioteca_interface, "Biblioteca"), (self.pesquisa_interface, "Pesquisa"), (self.lixeira_interface, "Lixeira")):
            item = self.navigationInterface.widget(pagina.objectName())
            if item is not None and hasattr(item, "setText"):
                item.setText(ui(texto))
        item = self.navigationInterface.widget("preferencias")
        if item is not None:
            item.setText(ui("Preferências"))
        self.aplicar_idioma(novo)

    def aplicar_idioma(self, codigo_idioma: str):
        """Aplica o idioma selecionado aos elementos principais da janela."""
        codigo = codigo_idioma if codigo_idioma in TRADUCOES else "pt"
        self.config["idioma"] = codigo
        self.config["idioma_definido"] = True
        self.setWindowTitle(f"{t('app_titulo', self.config)} - v{VERSAO}")

    def closeEvent(self, event):
        self.monitorar_clipboard = False
        if hasattr(self, "_clipboard_stop_event"):
            self._clipboard_stop_event.set()
        if hasattr(self, "_timer_barra_status"):
            self._timer_barra_status.stop()
        
        # Libera recursos do MediaViewer (para de tocar vídeo)
        try:
            if hasattr(self, "media_viewer_interface"):
                viewer = self.media_viewer_interface
                if hasattr(viewer, "video_viewer") and viewer.video_viewer:
                    viewer.video_viewer.parar()
                if hasattr(viewer, "_slideshow_timer") and viewer._slideshow_timer:
                    viewer._slideshow_timer.stop()
        except Exception as e:
            print(f"[GuidoApp] erro ao liberar MediaViewer: {e}")
        
        salvar_config(self.config)
        
        # Esvazia a lixeira definitivamente ao encerrar o aplicativo
        try:
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT caminho_temp FROM lixeira")
            for (caminho_temp,) in cursor.fetchall():
                try:
                    if caminho_temp and os.path.exists(caminho_temp):
                        if os.path.isdir(caminho_temp):
                            shutil.rmtree(caminho_temp, ignore_errors=True)
                        else:
                            os.remove(caminho_temp)
                except Exception:
                    pass
            cursor.execute("DELETE FROM lixeira")
            conn.commit()
            conn.close()
        except Exception:
            pass
        
        for handler in self.logger.handlers:
            handler.flush()
        
        event.accept()
        
    def sincronizar_biblioteca_em_segundo_plano(self, forcar=False):
        """Re-varre as pastas raiz em uma thread e atualiza o banco, sem travar a tela."""
        worker_atual = getattr(self, "_worker_sync", None)
        if worker_atual is not None and worker_atual.isRunning():
            return
        if not forcar and time.monotonic() - getattr(self, "_ultima_sincronizacao", 0) < 30:
            return
        raizes = pastas_raiz_biblioteca(self.config)
        worker = LibraryScanWorker(raizes, parent=self)
        worker.concluido.connect(self._ao_concluir_sincronizacao)
        worker.erro.connect(lambda msg: print(f"[Sync] {msg}"))
        self._worker_sync = worker
        worker.start()

    def _ao_concluir_sincronizacao(self, resultado):
        self._ultima_sincronizacao = time.monotonic()
        try:
            self.dashboard_interface._atualizar_estatisticas()
        except Exception as e:
            print(f"[Sync] erro ao atualizar a Dashboard: {e}")
        if resultado.get("novos", 0) or resultado.get("removidos", 0):
            try:
                bib = self.biblioteca_interface
                if self.stackedWidget.currentWidget() is bib:
                    bib._carregar_pasta(bib.pasta_atual)
                self.pesquisa_interface._atualizar_dados_pesquisa()
            except Exception as e:
                print(f"[Sync] erro ao atualizar as telas: {e}")

    def _conectar_eventos_pagina(self):
        """Chamada uma vez, depois que a janela principal é criada (ver bloco __main__)."""
        self._ultima_sincronizacao = time.monotonic()  # o splash acabou de sincronizar
        self.stackedWidget.currentChanged.connect(self._ao_mudar_pagina)

    def _ao_mudar_pagina(self, indice):
        widget = self.stackedWidget.widget(indice)
        viewer = getattr(self, "media_viewer_interface", None)

        # Saiu do visualizador (por qualquer caminho): encerra vídeo/áudio/imagem de verdade
        if viewer is not None and widget is not viewer:
            try:
                viewer.encerrar_midia()
            except Exception as e:
                print(f"[GuidoApp] erro ao encerrar a mídia: {e}")

        # Barra de status: a Biblioteca mostra o arquivo selecionado; as outras telas, nada
        if widget is not viewer:
            if widget is self.biblioteca_interface:
                try:
                    self.biblioteca_interface._atualizar_info_status()
                except Exception as e:
                    print(f"[GuidoApp] erro ao atualizar a barra de status: {e}")
            else:
                self.limpar_info_arquivo()

        # Entrou numa tela que mostra dados da biblioteca: sincroniza em segundo plano
        if widget in (self.dashboard_interface, self.biblioteca_interface, self.pesquisa_interface):
            self.sincronizar_biblioteca_em_segundo_plano()      

    def switchTo(self, widget):
        """Sobrescreve o switchTo do FluentWindow para sair da tela cheia ao trocar de tela."""
        try:
            viewer = getattr(self, "media_viewer_interface", None)
            if viewer is not None and getattr(viewer, "_tela_cheia", False):
                viewer._sair_tela_cheia()
        except Exception:
            pass
        super().switchTo(widget)

    def _sair_da_tela_cheia(self):
        """Restaura a janela ao estado normal, reexibindo a barra lateral, a titleBar e a barra de status."""
        try:
            viewer = getattr(self, "media_viewer_interface", None)
            if viewer is not None:
                viewer._sair_tela_cheia()
        except Exception as e:
            print(f"[GuidoApp] erro ao sair da tela cheia: {e}")

    def _diagnostico_modal(self):
        """TEMPORÁRIO: grava em Logs/diag_modal.txt o estado Qt e Win32 (janelas nativas,
        quem está habilitado e qual HWND está sob o mouse) enquanto o diálogo está aberto."""
        import ctypes
        from ctypes import wintypes
        from PyQt6.QtGui import QCursor

        user32 = ctypes.windll.user32
        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user32.WindowFromPoint.argtypes = [wintypes.POINT]
        user32.WindowFromPoint.restype = wintypes.HWND
        user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
        user32.GetParent.argtypes = [wintypes.HWND]
        user32.GetParent.restype = wintypes.HWND
        user32.IsWindowEnabled.argtypes = [wintypes.HWND]
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        user32.GetCapture.restype = wintypes.HWND
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.EnumChildWindows.argtypes = [wintypes.HWND, WNDENUMPROC, wintypes.LPARAM]

        caminho = os.path.join(pasta_aplicativo(), "Logs", "diag_modal.txt")
        estado = {"n": 0}

        def _linha(txt):
            try:
                with open(caminho, "a", encoding="utf-8") as f:
                    f.write(txt + "\n")
            except Exception:
                pass

        def _desc(w):
            if w is None:
                return "None"
            return f"{type(w).__name__}(objectName='{w.objectName()}')"

        def _hw(h):
            if not h:
                return "None"
            buf = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(h, buf, 256)
            r = wintypes.RECT()
            user32.GetWindowRect(h, ctypes.byref(r))
            return (
                f"{int(h):#x} classe={buf.value} visivel={bool(user32.IsWindowVisible(h))} "
                f"habilitado={bool(user32.IsWindowEnabled(h))} "
                f"rect=({r.left},{r.top},{r.right},{r.bottom})"
            )

        def _coletar():
            estado["n"] += 1
            _linha(f"--- amostra {estado['n']} ---")

            # Lado Qt
            pos = QCursor.pos()
            _linha(f"cursor Qt={pos.x()},{pos.y()}")
            dlg = QApplication.activeModalWidget()
            _linha(f"activeModalWidget={_desc(dlg)}")
            if dlg is not None:
                _linha(
                    f"  dialogo: isWindow={dlg.isWindow()} pai={_desc(dlg.parentWidget())} "
                    f"tem_windowHandle={'sim' if dlg.windowHandle() else 'nao'} "
                    f"modalidade={dlg.windowModality().name} visivel={dlg.isVisible()}"
                )
            _linha(
                f"GuidoApp: tem_windowHandle={'sim' if self.windowHandle() else 'nao'} "
                f"hwnd={int(self.winId()):#x} enabled(Qt)={self.isEnabled()}"
            )
            _linha(f"focusWidget={_desc(QApplication.focusWidget())}")

            # Lado Win32
            pt = wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            h = user32.WindowFromPoint(pt)
            _linha(f"cursor Win32={pt.x},{pt.y} | HWND sob o cursor (e seus pais):")
            nivel = 0
            while h and nivel < 6:
                _linha("  " + "  " * nivel + _hw(h))
                h = user32.GetParent(h)
                nivel += 1
            _linha(f"GetCapture={_hw(user32.GetCapture())}")
            _linha(f"GetForegroundWindow={_hw(user32.GetForegroundWindow())}")

            if estado["n"] in (1, 5):
                filhos = []

                def _cb(hwnd, lparam):
                    filhos.append(hwnd)
                    return True

                cb = WNDENUMPROC(_cb)
                user32.EnumChildWindows(int(self.winId()), cb, 0)
                _linha(f"HWNDs filhos da janela principal: {len(filhos)}")
                for hwnd in filhos[:40]:
                    _linha("  " + _hw(hwnd))

            if estado["n"] >= 8:
                timer.stop()

        try:
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(f"Diagnóstico modal v2 — {datetime.now()}\n")
        except Exception:
            pass

        timer = QTimer(self)
        timer.setInterval(1000)
        timer.timeout.connect(_coletar)
        timer.start()

# ==============================================================================
# 10. PONTO DE ENTRADA (INICIALIZAÇÃO DO APLICATIVO)
# ==============================================================================
if __name__ == "__main__":
    try:
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)

        setThemeColor(ACCENT_BLUE)

        icone_app = aplicar_icone_aplicativo(app)

        # 1) Estrutura básica e logger
        criar_estrutura()
        logger, _ = configurar_logger()
        conectar_db().close()

        # 2) Carrega config e pergunta idioma na primeira execução em janela modal
        config = carregar_config()
        configurar_aparencia(config)
        if not config.get("idioma_definido", False):
            dialog_idioma = IdiomaInicialDialog(obter_idioma(config))
            if icone_app is not None:
                dialog_idioma.setWindowIcon(icone_app)
            dialog_idioma.exec()
            config["idioma"] = dialog_idioma.idioma_escolhido()
            config["idioma_definido"] = True
            salvar_config(config)

        configurar_aparencia(config)
        flag=Path(pasta_aplicativo())/'Data'/'update-tools.flag'
        setup_components(update=flag.exists())
        if flag.exists(): flag.unlink()
        inicializar_vlc_embedded()
        raizes = pastas_raiz_biblioteca(config)

        # 3) Splash screen
        splash = SplashScreenDialog(VERSAO)
        if icone_app is not None:
            splash.setWindowIcon(icone_app)
        splash.lbl_etapa.setText(t("splash_atualizando", config))
        splash.show()
        splash.definir_etapa(5, t("splash_inicializando", config))

        # 4) Worker de varredura da biblioteca
        scan_worker = LibraryScanWorker(raizes, parent=None)
        scan_worker.progresso.connect(splash.definir_etapa)
        scan_worker.concluido.connect(splash.marcar_scan_concluido)
        scan_worker.erro.connect(lambda msg: print(f"[Splash] erro no scan: {msg}"))

        # 5) Quando o splash fechar, abre a janela principal
        janela_holder = {}

        def _abrir_janela_principal(resultado_scan):
            janela = GuidoApp()
            janela.config.update(config)
            janela.aplicar_idioma(obter_idioma(config))
            janela_holder["win"] = janela
            if icone_app is not None:
                janela.setWindowIcon(icone_app)
            janela.show()

            n = resultado_scan.get("novos", 0)
            r = resultado_scan.get("removidos", 0)
            t_total = resultado_scan.get("total", 0)
            janela.set_status_sistema(
                t("splash_pronta", config, total=t_total, novos=n, removidos=r),
                None
            )

            try:
                bib = janela.biblioteca_interface
                bib.pasta_atual = bib._pasta_raiz()
                bib._carregar_pasta(bib.pasta_atual)
            except Exception as e:
                print(f"[Aviso] falha ao carregar biblioteca na janela: {e}")

            try:
                janela._conectar_eventos_pagina()
            except Exception as e:
                print(f"[Aviso] falha ao conectar eventos de página: {e}")

        splash.carregamento_concluido.connect(_abrir_janela_principal)

        # 6) Inicia o scan (splash já está visível)
        scan_worker.start()

        sys.exit(app.exec())

    except Exception:
        try:
            logger, _ = configurar_logger()
            logger.exception("Erro fatal na inicialização/execução do aplicativo.")
        except Exception:
            pass
        raise