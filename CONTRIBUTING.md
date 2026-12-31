# Contribuindo

Fluxo usado pela equipe durante o MVP de 4 dias:

### 1. Branches (Ramos)

* **`main`**: ⛔ **PROIBIDO COMMIT DIRETO**. Apenas código pronto e testado entra aqui.
* **`develop`**: Branch de integração diária.
* **`feature/SCRUM-ID`**: Onde você trabalha.

### 2. Padrão de Nomes (Jira Integration)

Use sempre o ID do card do Jira para rastreabilidade.

* **Nome da Branch:** `feature/SCRUM-5-banco-vetorial`
* **Mensagem de Commit:** `feat(SCRUM-5): implementa conexão com chromadb`

### 3. Rotina Diária do Desenvolvedor

**☕ De Manhã (Antes de codar):**
Garanta que você tem a versão mais atual do projeto.

```bash
git checkout develop
git pull origin develop
git checkout -b feature/SCRUM-X-minha-tarefa

```

**✅ Ao Terminar uma Task:**

1. Verifique se o código roda sem erros.
2. Commit e Push:
```bash
git add .
git commit -m "feat(SCRUM-X): finalizei tal funcionalidade"
git push origin feature/SCRUM-X-minha-tarefa

```


3. Vá ao GitHub e abra um **Pull Request (PR)** da sua branch para a `develop`.
4. Avise no grupo: *"PR da Task X aberto, alguém revisa?"*

---

## Definição de Pronto (Definition of Done)

Uma tarefa só é considerada **PRONTA** quando:

1. Funciona na máquina local sem erros no terminal.
2. Não quebra o fluxo de outras áreas (ex: Login continua funcionando).
3. O código foi enviado via Pull Request e aprovado por 1 colega.
4. A tarefa foi movida para **Done** no Jira.

---

## Testes

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```
