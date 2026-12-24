import re, subprocess
import asyncio, uuid, webbrowser, ssl, base64
from pathlib import Path

CLIENT = str(uuid.uuid4())

async def execute(api, device=None, command=None):
    if device is None:
        devices = await api.async_get_device_list()
        return [(d["deviceId"], d["deviceInfo"].get("alias") or "Ar-condicionado")
                for d in devices or [] if isinstance(d, dict) and d.get("deviceId") and (d.get("deviceInfo") or {}).get("deviceType") == "DEVICE_AIR_CONDITIONER"]
    if command is not None:
        if isinstance(command, (int, float)):
            payload = {"temperatureInUnits": {"targetTemperature": command, "unit": "C"}}
        else:
            payload = {"operation": {"airConOperationMode": command}}
        await api.async_post_device_control(device, payload)
        await asyncio.sleep(2)
    return await api.async_get_device_status(device)

async def request(token, device, command):
    import aiohttp, certifi
    from thinqconnect.thinq_api import ThinQApi
    context = ssl.create_default_context(cafile=certifi.where())
    async def check_status(response):
        if response.status >= 400:
            try:
                data = await response.json(content_type=None)
                if isinstance(data, dict) and isinstance(data.get("error"), dict) and data["error"].get("code"):
                    return
            except (ValueError, aiohttp.ClientError):
                pass
            response.raise_for_status()

    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=context),
                                     raise_for_status=check_status) as session:
        return await execute(ThinQApi(session, token, "BR", CLIENT), device, command)

def temperatures(state):
    return next((v for v in state.get("temperatureInUnits", []) if v.get("unit") == "C"), {})

def diagnostic(exc):
    # Never return raw exceptions, request headers or response bodies to the UI.
    code = str(getattr(exc, "code", ""))
    status = getattr(exc, "status", None)
    if len(code) == 4 and code.isascii() and code.isdigit():
        if code in ("1103", "1218", "1302"):
            msg = "Token recusado. Copie o PAT completo do portal LG ou gere outro."
        elif code in ("1305", "1308", "1309"):
            msg = "Acesso negado. Confira as permissões de lista, estado e controle do PAT."
        elif code in ("1202", "1209", "1303", "1307"):
            msg = "Confira se o PAT pertence à conta ThinQ do Brasil (BR) usada no celular."
        else:
            msg = {"1304":"Confira os termos pendentes na conta LG.",
                   "1306":"Limite de consultas atingido. Aguarde antes de tentar novamente.",
                   "1222":"Aparelho desconectado. Confira o Wi-Fi no ThinQ.",
                   "2000":"Falha interna da LG. Tente mais tarde."}.get(code, "A LG não concluiu a solicitação.")
        return f"LG {code} · {msg}"
    if isinstance(status, int) and 400 <= status <= 599:
        msg = {401:"Autenticação recusada. Confira o PAT.",
               403:"Acesso recusado. Confira as permissões do PAT.",
               429:"Limite atingido. Aguarde e tente novamente."}.get(status, "Falha ao consultar o serviço LG.")
        return f"HTTP {status} · {msg}"
    kind = type(exc).__name__
    if isinstance(exc, (ImportError, FileNotFoundError)):
        return "APP 01 · Componente ausente. Execute Instalar.command na pasta completa."
    if isinstance(exc, ssl.SSLError) or "Certificate" in kind or "SSL" in kind:
        return "TLS · Certificado não validado. Confira a data do Mac e a rede."
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)):
        return "REDE 01 · A LG demorou a responder. Tente de novo."
    if isinstance(exc, OSError) or kind.startswith("ClientConnector"):
        return "REDE 02 · Não foi possível conectar à LG. Teste outra rede."
    return "APP 02 · Falha ao processar a solicitação (" + kind + ")."

class Bridge:
    def __init__(self):
        self._token = ""
        self._devices = []

    def card(self, top):
        import menu_mac
        if menu_mac._controller and top in (0, 1, 2):
            menu_mac._controller.stage = top

    def battery(self):
        result = subprocess.run(["/usr/bin/pmset", "-g", "batt"], capture_output=True, text=True, timeout=4)
        match = re.search(r"(\d+)%", result.stdout)
        return {"level": int(match[1]) if match else None, "ac": "AC Power" in result.stdout}

    def _default(self):
        import Foundation
        return Foundation.NSUserDefaults.standardUserDefaults()

    def shortcuts(self):
        settings = self._default()
        return [Path(p).stem if (p := settings.stringForKey_("BrisaSlot"+str(i))) else "" for i in (1,2)]

    def shortcut_icon(self, index):
        if index not in (1, 2):
            return ""
        path = self._default().stringForKey_("BrisaSlot"+str(index))
        if not path or not path.lower().endswith(".app"):
            return ""
        from PyObjCTools import AppHelper
        from threading import Event
        done = Event()
        result = []
        def read_icon():
            import AppKit as AK
            try:
                icon = AK.NSWorkspace.sharedWorkspace().iconForFile_(path).copy()
                icon.setSize_((64, 64))
                image = AK.NSImage.alloc().initWithSize_((64, 64))
                image.lockFocus()
                try:
                    icon.drawAtPoint_fromRect_operation_fraction_(
                        (0, 0), AK.NSZeroRect, AK.NSCompositingOperationSourceOver, 1.0)
                finally:
                    image.unlockFocus()
                bitmap = AK.NSBitmapImageRep.imageRepWithData_(image.TIFFRepresentation())
                png = bitmap.representationUsingType_properties_(AK.NSBitmapImageFileTypePNG, {})
                result.append(base64.b64encode(bytes(png)).decode("ascii"))
            except Exception:
                pass  # Keep the shortcut glyph if the system icon is unavailable.
            finally:
                done.set()
        AppHelper.callAfter(read_icon)
        done.wait(3)
        return result[0] if result else ""

    def choose(self, index):
        if index not in (1,2):
            return
        from PyObjCTools import AppHelper
        from threading import Event
        done = Event()
        def pick():
            import AppKit as AK
            try:
                panel = AK.NSOpenPanel.openPanel()
                panel.setDirectoryURL_(AK.NSURL.fileURLWithPath_("/Applications"))
                panel.setAllowedFileTypes_(["app"])
                panel.setCanChooseDirectories_(False)
                panel.setAllowsMultipleSelection_(False)
                panel.setLevel_(AK.NSFloatingWindowLevel + 1)
                AK.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
                if panel.runModal() == AK.NSModalResponseOK:
                    path = str(panel.URL().path())
                    if path.lower().endswith(".app"):
                        self._default().setObject_forKey_(path, "BrisaSlot"+str(index))
            finally:
                done.set()
        AppHelper.callAfter(pick)
        done.wait()
        return self.shortcuts()

    def reset_slot(self, index):
        if index in (1,2):
            self._default().removeObjectForKey_("BrisaSlot"+str(index))
        return self.shortcuts()

    def launch(self, index):
        if index in (1,2):
            path = self._default().stringForKey_("BrisaSlot"+str(index))
            if path and path.lower().endswith(".app") and Path(path).is_dir():
                return subprocess.run(["/usr/bin/open", str(path)], timeout=6).returncode == 0
        return False

    def portal(self):
        webbrowser.open("https://connect-pat.lgthinq.com/")

    def logout(self):
        self._token = ""
        self._devices = []

    def connect(self, token):
        self.logout()
        token = token.strip().strip('"').strip()
        if token.lower().startswith("bearer "):
            token = token[7:].strip()
        if not token or not token.isascii() or not token.isprintable() or " " in token:
            return {"error": "PAT · Cole apenas o token, sem espaços ou quebras de linha."}
        try:
            self._devices = asyncio.run(request(token.strip(), None, None))
            if self._devices:
                self._token = token.strip()
            return [name for _, name in self._devices]
        except Exception as exc:
            return {"error": diagnostic(exc)}

    def control(self, index, command):
        try:
            if command not in (None, "POWER_ON", "POWER_OFF") and not (
                isinstance(command, (int, float)) and 10 <= command <= 40):
                return None
            device = self._devices[index][0]
            state = asyncio.run(request(self._token, device, command))
            return dict(temperatures(state), power=state.get("operation", {}).get("airConOperationMode"))
        except Exception as exc:
            return {"error": diagnostic(exc)}

def page(demo=False):
    folder = Path(__file__).parent / "ui"
    html = (folder / "index.html").read_text(encoding="utf8")
    for font in folder.glob("*.ttf"):
        data = base64.b64encode(font.read_bytes()).decode()
        html = html.replace(font.name, "data:font/ttf;base64," + data)
    return html.replace("const demo=false", "const demo=true") if demo else html

if __name__ == "__main__":
    import webview
    from menu_mac import start_menu
    window = webview.create_window("Brisa", html=page(), js_api=Bridge(), width=360, height=490, frameless=True, easy_drag=False, hidden=True, transparent=True,
                          min_size=(360,490), resizable=False, background_color="#252525")
    webview.start(start_menu, (window,), private_mode=True)
