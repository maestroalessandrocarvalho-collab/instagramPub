#!/usr/bin/env python3
"""Publica fotos/carrosséis no Instagram via API do Instagram com login do Instagram.

Fluxo de publicação:
  1. Hospeda cada imagem local em catbox.moe (a API exige URL pública).
  2. Cria um container de mídia por imagem em {GRAPH_BASE}/{ver}/{USER_ID}/media.
  3. Com 2+ imagens, monta o container do carrossel (media_type=CAROUSEL).
  4. Publica em /media_publish.

Modos:
  --check                 valida o token e mostra os dados da conta
  --refresh               renova um token de 60 dias (recomendado nesta conta)
  --exchange              troca um token CURTO (do fluxo OAuth) por um de 60 dias;
                          exige IG_APP_SECRET. Se o token já for longo, cai para refresh.
  --images a.jpg b.jpg    imagens a publicar (1 = foto única, 2+ = carrossel)
  --caption "texto"       legenda da publicação
  --dry-run               faz tudo menos o /media_publish final
"""

import argparse
import os
import sys
import time
from pathlib import Path

import requests

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def load_env():
    env = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                env[key.strip()] = value.strip()
    for key in list(env):
        env[key] = os.environ.get(key, env[key])
    return env


ENV = load_env()
USER_ID = ENV.get("INSTAGRAM_USER_ID", "")
TOKEN = ENV.get("INSTAGRAM_ACCESS_TOKEN", "")
APP_SECRET = ENV.get("IG_APP_SECRET", "")
VERSION = ENV.get("META_API_VERSION", "v21.0")
GRAPH_BASE = ENV.get("GRAPH_BASE", "https://graph.instagram.com").rstrip("/")


def die(msg):
    print(f"ERRO: {msg}", file=sys.stderr)
    sys.exit(1)


def require_token():
    if not TOKEN or TOKEN == "COLE_O_TOKEN_NOVO_AQUI":
        die(f"preencha INSTAGRAM_ACCESS_TOKEN em {ENV_PATH}")


def api(method, path, **params):
    url = f"{GRAPH_BASE}/{VERSION}/{path}"
    params["access_token"] = TOKEN
    resp = (requests.get if method == "GET" else requests.post)(
        url, params=params, timeout=60
    )
    data = resp.json()
    if "error" in data:
        err = data["error"]
        die(f"{path}: {err.get('message')} (code {err.get('code')}, "
            f"subcode {err.get('error_subcode')})")
    return data


def check():
    require_token()
    me = api("GET", "me", fields="user_id,username,account_type,name")
    print("Token OK. Conta validada:")
    for key, value in me.items():
        print(f"  {key}: {value}")
    if USER_ID and str(me.get("user_id", me.get("id"))) != USER_ID:
        print(f"AVISO: user_id retornado difere do .env ({USER_ID})")


def save_token(new_token, days):
    text = ENV_PATH.read_text()
    text = text.replace(f"INSTAGRAM_ACCESS_TOKEN={TOKEN}",
                        f"INSTAGRAM_ACCESS_TOKEN={new_token}")
    ENV_PATH.write_text(text)
    print(f"Token de longa duração salvo no .env (expira em ~{days} dias).")


def refresh():
    """Renova um token de 60 dias já existente (grant_type=ig_refresh_token).

    É o caminho certo quando o token veio do botão 'Gerar token' do painel da
    Meta, que já entrega um token de 60 dias. Não precisa de IG_APP_SECRET.
    """
    require_token()
    resp = requests.get(
        f"{GRAPH_BASE}/refresh_access_token",
        params={"grant_type": "ig_refresh_token", "access_token": TOKEN},
        timeout=60,
    )
    data = resp.json()
    if "error" in data:
        die(f"refresh: {data['error'].get('message')}")
    save_token(data["access_token"], data.get("expires_in", 0) // 86400)


def exchange():
    require_token()
    if not APP_SECRET:
        die(f"preencha IG_APP_SECRET em {ENV_PATH} para trocar o token")
    resp = requests.get(
        f"{GRAPH_BASE}/access_token",
        params={
            "grant_type": "ig_exchange_token",
            "client_secret": APP_SECRET,
            "access_token": TOKEN,
        },
        timeout=60,
    )
    data = resp.json()
    if "error" in data:
        # Subcode 2207055: o token já é longo -> não dá para trocar, só renovar.
        if data["error"].get("error_subcode") == 2207055:
            print("Token já é de longa duração; usando refresh em vez de exchange.")
            refresh()
            return
        die(f"exchange: {data['error'].get('message')}")
    save_token(data["access_token"], data.get("expires_in", 0) // 86400)


def upload_catbox(path):
    with open(path, "rb") as fh:
        resp = requests.post(
            "https://catbox.moe/user/api.php",
            data={"reqtype": "fileupload"},
            files={"fileToUpload": (Path(path).name, fh)},
            timeout=120,
        )
    resp.raise_for_status()
    url = resp.text.strip()
    if not url.startswith("http"):
        die(f"catbox recusou {path}: {url}")
    return url


def wait_ready(container_id):
    for _ in range(30):
        data = api("GET", container_id, fields="status_code")
        status = data.get("status_code")
        if status == "FINISHED":
            return
        if status == "ERROR":
            die(f"container {container_id} falhou no processamento")
        time.sleep(3)
    die(f"container {container_id} não ficou pronto a tempo")


def publish(images, caption, dry_run):
    require_token()
    if not USER_ID:
        die("INSTAGRAM_USER_ID vazio no .env")
    for img in images:
        if not img.startswith("http") and not Path(img).is_file():
            die(f"arquivo não encontrado: {img}")

    urls = []
    for img in images:
        if img.startswith("http"):
            url = img
            print(f"  usando URL direta: {url}")
        else:
            url = upload_catbox(img)
            print(f"  hospedada: {img} -> {url}")
        urls.append(url)

    if len(urls) == 1:
        container = api("POST", f"{USER_ID}/media",
                        image_url=urls[0], caption=caption)["id"]
        print(f"  container único: {container}")
    else:
        children = []
        for url in urls:
            child = api("POST", f"{USER_ID}/media",
                        image_url=url, is_carousel_item="true")["id"]
            print(f"  container filho: {child}")
            children.append(child)
        container = api("POST", f"{USER_ID}/media",
                        media_type="CAROUSEL",
                        children=",".join(children),
                        caption=caption)["id"]
        print(f"  container do carrossel: {container}")

    wait_ready(container)
    if dry_run:
        print(f"DRY-RUN: pronto para publicar (creation_id={container}), "
              "nada foi postado.")
        return
    result = api("POST", f"{USER_ID}/media_publish", creation_id=container)
    media_id = result["id"]
    link = api("GET", media_id, fields="permalink").get("permalink", "")
    print(f"PUBLICADO! media_id={media_id} {link}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--exchange", action="store_true")
    parser.add_argument("--images", nargs="+", default=[])
    parser.add_argument("--caption", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.check:
        check()
    elif args.refresh:
        refresh()
    elif args.exchange:
        exchange()
    elif args.images:
        publish(args.images, args.caption, args.dry_run)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
