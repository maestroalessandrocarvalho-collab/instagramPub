# Publicar no Instagram a partir do Cowork

Guia para rodar a publicação numa sessão do **Cowork**. O fluxo, o script e o
token são os mesmos usados na sessão do Code — só muda o ambiente.

> ⚠️ **Pré-requisito que só você resolve:** a rede do ambiente do Cowork precisa
> estar **liberada** para `graph.instagram.com`, `graph.facebook.com` e
> `raw.githubusercontent.com`. Sem isso a publicação falha na conexão (código 000).
> Isso se configura na mesma tela onde a rede do ambiente do Code foi liberada.

## Passo a passo (colar na sessão do Cowork)

### 1. Testar a rede

```bash
curl -s -o /dev/null -w "instagram: %{http_code}\n" --max-time 15 https://graph.instagram.com/
curl -s -o /dev/null -w "github raw: %{http_code}\n" --max-time 15 https://raw.githubusercontent.com/
```

Esperado: `instagram: 400` (normal sem token) e `github raw: 200`.
Se vier `000`, a rede ainda está travada — pare aqui e libere no ambiente.

### 2. Pegar o script (já está no repositório público)

```bash
git clone https://github.com/maestroalessandrocarvalho-collab/instagramPub.git
cd instagramPub
git checkout claude/instagram-code-migration-8mprsp
```

(Se o repo já estiver clonado, só `git pull`.)

### 3. Criar o `.env` com o token

O `.env` **não** vem no repositório (fica no `.gitignore` por segurança). Recrie-o
colando o token de 60 dias:

```bash
cat > claude-instagram/.env <<'EOF'
INSTAGRAM_USER_ID=17841458379771636
INSTAGRAM_USERNAME=diaconoalessandrocarvalho
INSTAGRAM_ACCESS_TOKEN=COLE_O_TOKEN_DE_60_DIAS_AQUI
IG_APP_ID=1342318913996861
IG_APP_SECRET=
META_API_VERSION=v21.0
GRAPH_BASE=https://graph.instagram.com
EOF
```

### 4. Instalar dependência e validar

```bash
pip install --quiet requests
python3 claude-instagram/scripts/publish_instagram.py --check
```

Deve mostrar a conta `diaconoalessandrocarvalho`.

### 5. Renovar o token (quando estiver perto de 60 dias)

```bash
python3 claude-instagram/scripts/publish_instagram.py --refresh
```

Renova por mais ~60 dias e salva no `.env`. Não precisa da chave secreta.

### 6. Publicar

O `catbox.moe` bloqueia uploads destes ambientes (erro 412), então use **URLs
públicas** para as imagens. Os slides de teste já estão no repo:

```bash
BASE="https://raw.githubusercontent.com/maestroalessandrocarvalho-collab/instagramPub/claude/instagram-code-migration-8mprsp/claude-instagram/slides"
python3 claude-instagram/scripts/publish_instagram.py \
  --images "$BASE/slide1.jpg" "$BASE/slide2.jpg" "$BASE/slide3.jpg" \
  --caption "Sua legenda aqui"
```

Para publicar **suas** imagens: faça commit delas no repositório (qualquer pasta)
e aponte para as URLs `raw.githubusercontent.com` correspondentes — ou use
qualquer outra URL pública de imagem. Uma imagem só = foto única; duas ou mais =
carrossel. Use `--dry-run` para simular sem postar.

## Resumo dos dados da conta

| Item | Valor |
|------|-------|
| App na Meta | PublicadorClau |
| IG_APP_ID | 1342318913996861 |
| Conta | diaconoalessandrocarvalho (Diacono Alessandro Carvalho) |
| INSTAGRAM_USER_ID | 17841458379771636 |
| Base da API | https://graph.instagram.com — v21.0 |
