from base64 import b64encode
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageDraw, ImageFont
import requests
import streamlit as st


PLACES = {
    '敦煌书局': '翻阅敦煌主题图书，认识石窟艺术和壁画。',
    '敦煌印局': '看敦煌纹样如何变成印章，了解拓印体验。',
    '敦煌食局': '从驴肉黄面和杏皮水认识敦煌的家乡味道。',
}

INTERESTS = {
    '看书与壁画': '敦煌书局',
    '体验纹样与印章': '敦煌印局',
    '品尝当地美食': '敦煌食局',
}

ACTIVITIES = {
    '敦煌书局': '一起翻翻敦煌主题图书，找找书里的壁画',
    '敦煌印局': '一起看看敦煌纹样是怎么变成印章的',
    '敦煌食局': '一起尝尝驴肉黄面，再喝杯杏皮水',
}

TONES = {
    '轻松': '像平时聊天一样轻松活泼',
    '温暖': '语气自然温暖，表达一起出游的期待',
}

FONT_OPTIONS = {
    '宋体': 'serif',
    '黑体': 'sans',
    '楷体': 'kai',
