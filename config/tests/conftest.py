# tests/conftest.py
import pytest
import io
from reportlab.pdfgen import canvas

@pytest.fixture
def mock_pdf_file():
    """
    Cria um arquivo PDF válido na memória com o texto 'O segredo da empresa é: O Projeto Alea-Lumen vai mudar o mundo.'
    """
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    p.drawString(100, 750, "CONFIDENCIAL: O segredo da empresa é azul.")
    p.drawString(100, 730, "O Projeto Alea-Lumen vai mudar o mercado de IA.")
    p.showPage()
    p.save()
    
    buffer.seek(0)
    # atributo name para enganar o Streamlit/PyPDF
    buffer.name = "segredo_teste.pdf" 
    return buffer