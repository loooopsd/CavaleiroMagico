"""Caminhos do motor, num lugar só (portátil: clone em qualquer pasta).

Variáveis de ambiente opcionais (sem elas, valem os caminhos deste PC):
  ANIMEIF_ROOT    pasta do repo           (padrão: a pasta deste arquivo)
  ANIMEIF_MUSIC   biblioteca de som/música (padrão: D:\\animeifmusic)
  ANIMEIF_VIDEOS  vídeos prontos           (padrão: D:\\animeif-videos)
  BLENDER_EXE     executável do Blender    (padrão: Blender 5.2 em Program Files)

Uso nos scripts (funciona com `python -I` e no Blender com `-P`; nº de '..' = profundidade do script):
  import os, sys; sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
  from animeif_cfg import ROOT, MUSIC, SFX, BLENDER
"""
import os

ROOT = os.environ.get('ANIMEIF_ROOT') or os.path.dirname(os.path.abspath(__file__))
MUSIC = os.environ.get('ANIMEIF_MUSIC') or r'D:\animeifmusic'
SFX = os.path.join(MUSIC, 'sfx')
VIDEOS = os.environ.get('ANIMEIF_VIDEOS') or r'D:\animeif-videos'
BLENDER = os.environ.get('BLENDER_EXE') or r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
BLENDER_EXE = BLENDER
RENDERS = os.path.join(ROOT, 'renders')
