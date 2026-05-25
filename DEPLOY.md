# Guia de Deploy — Colocar o Checklist online no Render

Ao final deste guia sua aplicação estará acessível por um link público,
de qualquer dispositivo, sem custo.

---

## PARTE 1 — Criar conta no GitHub e subir o projeto

O Render publica o código direto do GitHub. Então o primeiro passo é
colocar o projeto lá.

### 1.1 Criar conta no GitHub

1. Acesse **https://github.com**
2. Clique em **Sign up**
3. Preencha e-mail, senha e nome de usuário
4. Confirme o e-mail que receberá

### 1.2 Instalar o Git no computador

1. Acesse **https://git-scm.com/download/win**
2. Baixe e execute o instalador
3. Mantenha todas as opções padrão e clique em **Next** até instalar
4. Verifique abrindo um terminal novo e digitando:
   ```
   git --version
   ```
   Deve aparecer algo como `git version 2.x.x`

### 1.3 Configurar o Git com seu nome e e-mail

No terminal (PowerShell ou terminal do VS Code), execute os dois comandos
abaixo substituindo pelo seu nome e e-mail do GitHub:

```
git config --global user.name "Seu Nome"
git config --global user.email "seu@email.com"
```

### 1.4 Criar o repositório no GitHub

1. Acesse **https://github.com/new**
2. Em **Repository name** digite: `checklist-app`
3. Deixe como **Public**
4. NÃO marque nenhuma opção adicional (sem README, sem .gitignore)
5. Clique em **Create repository**
6. Copie a URL que aparece na tela (ex: `https://github.com/seuusuario/checklist-app.git`)

### 1.5 Enviar o projeto para o GitHub

No terminal do VS Code, dentro da pasta `checklist-app`, execute estes
comandos um por um:

```
git init
git add .
git commit -m "primeiro commit"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/checklist-app.git
git push -u origin main
```

> Substitua a URL pelo endereço do seu repositório copiado no passo anterior.
> Se pedir login, entre com seu usuário e senha do GitHub.

Quando terminar, atualize a página do GitHub — os arquivos do projeto
devem aparecer lá.

---

## PARTE 2 — Hospedar no Render (gratuito)

### 2.1 Criar conta no Render

1. Acesse **https://render.com**
2. Clique em **Get Started for Free**
3. Clique em **Continue with GitHub** e autorize o acesso
4. Confirme o e-mail se solicitado

### 2.2 Criar o serviço web

1. No painel do Render, clique em **New +** → **Web Service**
2. Clique em **Connect** ao lado do repositório `checklist-app`
3. Preencha as configurações:

| Campo | Valor |
|---|---|
| Name | checklist-app |
| Region | Oregon (US West) |
| Branch | main |
| Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn app:app` |

4. Em **Instance Type** selecione **Free**
5. Clique em **Create Web Service**

### 2.3 Aguardar o deploy

O Render vai instalar as dependências e iniciar o servidor.
Isso leva 2-5 minutos na primeira vez.

Você pode acompanhar o progresso na aba **Logs**.

Quando aparecer `==> Your service is live 🎉`, o deploy terminou.

### 2.4 Acessar a aplicação

No topo da página do Render aparecerá um link no formato:
```
https://checklist-app-xxxx.onrender.com
```

Abra esse link em qualquer dispositivo — computador, celular, tablet.
A aplicação estará funcionando! 🎉

---

## PARTE 3 — Atualizar o projeto no futuro

Toda vez que você modificar o código e quiser publicar as mudanças:

```
git add .
git commit -m "descrição do que mudou"
git push
```

O Render detecta automaticamente o push e faz um novo deploy.

---

## Observações importantes

**Banco de dados no plano gratuito:**
O Render no plano gratuito usa um sistema de arquivos temporário —
o banco `checklist.db` é apagado quando o servidor reinicia (isso
acontece após ~15 minutos sem uso no plano free).

Para manter os dados permanentes sem custo, a solução é usar o
**Render PostgreSQL** (banco gratuito separado) ou o **Supabase**
(PostgreSQL gratuito externo). Quando quiser evoluir para isso,
é o próximo passo natural do projeto.

**Servidor adormece no plano gratuito:**
Após 15 minutos sem acesso, o servidor "dorme" e demora ~30 segundos
para acordar na próxima visita. Isso é normal no plano gratuito.
