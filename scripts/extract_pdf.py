#!/usr/bin/env python3
"""PDF文本提取"""
import pdfplumber, re

def extract_text_from_pdf(pdf_path):
    """提取PDF全文文本"""
    text_parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
    
    full_text = "\n".join(text_parts)
    
    # 基础清洗
    full_text = re.sub(r'\f', ' ', full_text)  # 换页符
    full_text = re.sub(r'\s+', ' ', full_text)  # 多空格
    # 去除参考文献节（通常以References / Bibliography开头）
    full_text = re.sub(r'(?i)\n(?:references|bibliography|acknowledgements?)\n.*',
                       '', full_text, flags=re.DOTALL)
    
    return full_text
