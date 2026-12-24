"""Build the public catalog from published game releases."""
import datetime, hashlib, json, os, re, shutil, subprocess, tempfile
from pathlib import Path
from urllib.request import urlopen, Request

REPO = "sacvek/GamePort"
PUBLIC = Path("public")
SDK = Path(os.environ["ANDROID_HOME"]) / "build-tools"
TOOLS = sorted(p for p in SDK.iterdir() if (p/"apksigner").is_file() and (p/"aapt").is_file())[-1]

def releases():
    page = 1
    while True:
        url = f"https://api.github.com/repos/{REPO}/releases?per_page=100&page={page}"
        with urlopen(Request(url, headers={"User-Agent":"GamePort-catalog","Authorization":"Bearer "+os.environ["GH_TOKEN"]}), timeout=60) as response:
            batch = json.load(response)
        for release in batch:
            if not release["draft"] and not release["prerelease"]:
                yield release
        if len(batch)<100:
            return
        page += 1

def fetch(asset, dest):
    url = asset["browser_download_url"]
    if not url.startswith(f"https://github.com/{REPO}/releases/download/"):
        raise ValueError("Unexpected release URL")
    with urlopen(url, timeout=180) as src, dest.open("wb") as out:
        shutil.copyfileobj(src,out,1024*1024)
    if dest.stat().st_size != asset["size"]:
        raise IOError("Incomplete download")
    with dest.open("rb") as stream:
        digest = hashlib.file_digest(stream,"sha256").hexdigest()
    if asset.get("digest") and asset["digest"] != "sha256:"+digest:
        raise IOError("Digest mismatch")
    return digest

def inspect(release):
    files=release["assets"]
    apks=[a for a in files if a["name"].lower().endswith(".apk")]
    if not apks:
        return
    if len(apks)!=1:
        raise ValueError("Upload one APK per release")
    asset=apks[0]
    with tempfile.TemporaryDirectory() as folder:
        apk=Path(folder)/"game.apk"
        digest=fetch(asset,apk)
        subprocess.run([TOOLS/"apksigner","verify",apk],check=True,timeout=180)
        info=subprocess.check_output([TOOLS/"aapt","dump","badging",apk],timeout=90).decode("utf8","replace")
        meta=re.search(r"package: name='([a-zA-Z0-9_.]+)' versionCode='(\d+)' versionName='([^']*)'",info)
        if not meta or "launchable-activity:" not in info or " split='" in info:
            raise ValueError("Expected standalone Android game")
        pkg,code,version=meta.groups()
        if pkg=="app.gameport.mobile":
            return
        ts=datetime.datetime.fromisoformat(release["published_at"].replace("Z","+00:00"))
        game=dict(pkg=pkg,title=(release["name"] or release["tag_name"])[:100],version=version or code,
                  code=int(code),sha256=digest,bytes=asset["size"],url=asset["browser_download_url"],added=int(ts.timestamp()*1000))
        for art in files:
            if art["name"].lower().endswith(".png") and art["size"]<=5242880:
                image=Path(folder)/"cover.png"
                cover=fetch(art,image)[:32]+".png"
                with image.open("rb") as f:
                    header=f.read(24)
                if header.startswith(b"\x89PNG\r\n\x1a\n") and int.from_bytes(header[16:20],"big")*int.from_bytes(header[20:24],"big")<=16000000:
                    shutil.copyfile(image,PUBLIC/"files"/cover)
                    game["cover"]=cover
                break
        return game

def main():
    (PUBLIC/"files").mkdir(parents=True,exist_ok=True)
    games={}
    for release in releases():
        g=inspect(release)
        if g and (g["pkg"] not in games or g["code"]>games[g["pkg"]]["code"]):
            games[g["pkg"]]=g
    data=json.dumps(sorted(games.values(),key=lambda g:-g["added"]),ensure_ascii=False)
    if len(data.encode())>2097152:
        raise ValueError("Catalog exceeds 2 MiB")
    (PUBLIC/"catalog.json").write_text(data,encoding="utf8")
    shutil.copyfile("index.html",PUBLIC/"index.html")
    print("Published games:",len(games))

if __name__=="__main__":
    main()
