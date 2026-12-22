"""Ferramentas de publicação do Brisa. A chave privada fica fora do projeto."""
import base64
import os
import platform
import plistlib
import re
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

REPO = "walkerzito/Brisa"
ROOT = f"https://github.com/{REPO}/releases"
NS = "http://www.andymatuschak.org/xml-namespaces/sparkle"
ARCH = platform.machine()
VERSION = Path("VERSION").read_text().strip()


def configure():
    path = Path("dist/Brisa.app/Contents/Info.plist")
    info = plistlib.loads(path.read_bytes())
    public = Path("sparkle.pub").read_text().strip()
    if len(base64.b64decode(public, validate=True)) != 32:
        raise ValueError("Chave pública inválida")
    info.update(CFBundleVersion=VERSION, CFBundleShortVersionString=VERSION,
                CFBundleIdentifier="io.github.walkerzito.brisa",
                SUFeedURL=f"{ROOT}/latest/download/appcast-{ARCH}.xml",
                SUPublicEDKey=public, SUEnableAutomaticChecks=True,
                SUScheduledCheckInterval=86400)
    path.write_bytes(plistlib.dumps(info))


def setup():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    dest = Path("sparkle.pub")
    secrets = subprocess.check_output(["gh", "secret", "list", "-R", REPO, "--json", "name"])
    if b'"BRISA_SIGNING_KEY"' in secrets or dest.exists():
        if not (dest.exists() and b'"BRISA_SIGNING_KEY"' in secrets):
            raise SystemExit("Configuração incompleta. Preserve a chave existente.")
        return
    key = Ed25519PrivateKey.generate()
    dest.write_bytes(base64.b64encode(key.public_key().public_bytes_raw()) + b"\n")
    subprocess.run(["gh", "secret", "set", "BRISA_SIGNING_KEY", "-R", REPO],
                   input=base64.b64encode(key.private_bytes_raw()), check=True)


def sign():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = Ed25519PrivateKey.from_private_bytes(base64.b64decode(os.environ.pop("BRISA_SIGNING_KEY")))
    if key.public_key().public_bytes_raw() != base64.b64decode(Path("sparkle.pub").read_bytes()):
        raise ValueError("Chave incorreta")
    archive = Path(f"Brisa-{ARCH}.zip")
    signature = key.sign(archive.read_bytes())
    key.public_key().verify(signature, archive.read_bytes())
    ET.register_namespace("sparkle", NS)
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "Brisa"
    item = ET.SubElement(channel, "item")
    ET.SubElement(item, "title").text = "Brisa " + VERSION
    ET.SubElement(item, f"{{{NS}}}version").text = VERSION
    ET.SubElement(item, "enclosure", {"url": f"{ROOT}/download/v{VERSION}/{archive.name}",
                  "type": "application/octet-stream", "length": str(archive.stat().st_size),
                  f"{{{NS}}}edSignature": base64.b64encode(signature).decode()})
    ET.ElementTree(rss).write(f"appcast-{ARCH}.xml", encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", VERSION):
        raise ValueError("Versão inválida")
    {"setup": setup, "configure": configure, "sign": sign}[sys.argv[1]]()
