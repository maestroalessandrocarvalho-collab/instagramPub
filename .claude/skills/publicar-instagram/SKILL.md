---
name: publicar-instagram
description: Publica uma foto ou carrossel no Instagram da conta diaconoalessandrocarvalho a partir de imagens que o usuário anexa no chat (ou de arquivos/URLs), usando o script claude-instagram/scripts/publish_instagram.py. Use quando o usuário pedir para publicar/postar no Instagram, mandar imagens de um carrossel/citação com arte para o ar, ou trazer arte finalizada no Cowork para publicar pelo Code.
---

# Publicar no Instagram (lado do Code)

Esta skill executa a publicação de verdade. O ambiente do Code tem a rede
liberada para `graph.instagram.com`; o Cowork e o Chat não conseguem publicar.
O usuário finaliza a arte no Cowork, traz a imagem para cá (anexando no chat) e
esta skill posta.

## Contexto fixo da conta

- Conta: `diaconoalessandrocarvalho` (INSTAGRAM_USER_ID `17841458379771636`)
- App na Meta: PublicadorClau, IG_APP_ID `1342318913996861`
- API: `https://graph.instagram.com` v21.0
- Script: `claude-instagram/scripts/publish_instagram.py`
- O `.env` fica em `claude-instagram/.env` e é **gitignored** (nunca commitar o token).

## Passo a passo

### 1. Garantir o token

O `.env` não persiste entre sessões novas do Code (é gitignored). Nesta ordem:

1. Se `claude-instagram/.env` já existe com `INSTAGRAM_ACCESS_TOKEN` preenchido
   (diferente de `COLE_O_TOKEN_NOVO_AQUI`), siga.
2. Senão, se existir a variável de ambiente `INSTAGRAM_ACCESS_TOKEN`, recrie o
   `.env` a partir dela (modelo abaixo).
3. Senão, **peça ao usuário** um token de 60 dias (Painel da Meta > "Configuração
   da API com login do Instagram" > seção 2 > "Gerar token") e grave no `.env`.

Modelo do `.env`:

```
INSTAGRAM_USER_ID=17841458379771636
INSTAGRAM_USERNAME=diaconoalessandrocarvalho
INSTAGRAM_ACCESS_TOKEN=<token>
IG_APP_ID=1342318913996861
IG_APP_SECRET=
META_API_VERSION=v21.0
GRAPH_BASE=https://graph.instagram.com
```

Dica para não repetir isso toda sessão: guardar `INSTAGRAM_ACCESS_TOKEN` como
**variável de ambiente do ambiente Default** (nas configurações do ambiente do
Code). Aí toda sessão nova já nasce com o token.

Valide sempre antes de postar:

```bash
pip install --quiet requests
python3 claude-instagram/scripts/publish_instagram.py --check
```

Se o token estiver perto de expirar, renove (não precisa de app secret):

```bash
python3 claude-instagram/scripts/publish_instagram.py --refresh
```

### 2. Reunir as imagens

- Se o usuário **anexou imagens** no chat, salve cada uma em
  `claude-instagram/uploads/<AAAA-MM-DD>/slideN.jpg` (JPEG/PNG, de preferência
  1080x1080 ou 1080x1350). Preserve a ordem que o usuário indicar.
- O usuário também pode apontar arquivos já no repo ou URLs públicas.
- 1 imagem = foto única; 2 ou mais = carrossel.

### 3. Hospedar via repo (catbox está bloqueado)

O `catbox.moe` recusa uploads destes IPs (HTTP 412). Por isso hospedamos as
imagens no próprio repositório público e usamos as URLs `raw.githubusercontent.com`:

```bash
git add claude-instagram/uploads/
git commit -m "Add images to publish on Instagram"
git push -u origin <branch-atual>
```

Monte as URLs (use a branch atual do repo):

```
https://raw.githubusercontent.com/maestroalessandrocarvalho-collab/instagramPub/<branch>/claude-instagram/uploads/<AAAA-MM-DD>/slideN.jpg
```

### 4. Publicar

Confirme a legenda com o usuário. Opcional: simular primeiro com `--dry-run`.

```bash
python3 claude-instagram/scripts/publish_instagram.py \
  --images "<url1>" "<url2>" ... \
  --caption "<legenda>"
```

O script cria os containers de mídia, monta o carrossel (se 2+), publica em
`/media_publish` e imprime `PUBLICADO! media_id=... <permalink>`.

### 5. Confirmar

Devolva ao usuário o **permalink** do post. Se algo falhar, mostre a mensagem de
erro exata do script (ele já traduz os erros da Graph API).

## Observações

- O script aceita tanto arquivos locais quanto URLs `http(s)` em `--images`.
- Nunca commitar o `.env` nem o token.
- Se o usuário quiser apagar um post depois, isso exige outra chamada à API
  (não coberta por esta skill) — avise.
