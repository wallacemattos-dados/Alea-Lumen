
<<<<<<< Updated upstream
=======
def process_uploaded_file(uploaded_file):
    '''
    Lê um arquivo em PDF (Upload do Streamlit), extrai o texto e salva no banco.
    '''
    try:
        # 1. Extração de Texto do PDF
        pdf_reader = PdfReader(uploaded_file)
        text = ""  # Variável acumuladora
        
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        
        # Debug: Mostra no terminal quantos caracteres leu (ajuda a ter certeza)
        print(f"DEBUG: Texto extraído com {len(text)} caracteres.")

        if not text.strip():
            return {"status": "error", "message": "O PDF parece estar vazio ou é uma imagem (sem texto selecionável)."}
        
        # 2. Divisor de Texto do PDF
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        chunks = text_splitter.split_text(text)
        
        if not chunks:
            return {"status": "error", "message": "Não foi possível dividir o texto em chunks."}
        
        # 3. Prepara Metadados
        # Garante que pegamos o nome corretamente, mesmo se for bytesIO
        filename = getattr(uploaded_file, 'name', 'arquivo_upload.pdf')
        metadatas = [{"source": filename, "chunk_index": i} for i in range(len(chunks))]

        # 4. Salvar no Banco
        success = add_documents_to_db(chunks, metadatas)

        if success:
            return {
                "status": "success",
                "message": f"Processado com Sucesso!",
                "details": f"Arquivo '{filename}' gerou {len(chunks)} fragmentos de conhecimento."
            }
        else:
            return {"status": "error", "message": "Falha ao salvar no banco de dados."}

    except Exception as e:
        return {"status": "error", "message": f"Erro interno ao processar arquivo: {str(e)}"}
>>>>>>> Stashed changes
