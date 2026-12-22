"""Brisa para Windows. O NotifyIcon é criado na thread da janela WinForms."""
import ctypes
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
user32 = ctypes.windll.user32
tray = None


def alert(message):
    user32.MessageBoxW(None, message, "Brisa", 0x40)


class Tray:
    def __init__(self, window):
        import System.Windows.Forms as forms
        from System.Drawing import Point, Size
        self.forms = forms
        self.Point, self.Size = Point, Size
        self.form = window.native
        self.last_hide = 0
        self.exiting = False
        self.icon = forms.NotifyIcon()
        self.icon.Text = "Brisa • LG ThinQ"
        self.icon.Icon = self.form.Icon
        self.menu = forms.ContextMenuStrip()
        self.menu.Items.Add("Abrir Brisa").Click += self.show
        self.menu.Items.Add("Encerrar Brisa").Click += self.quit
        self.icon.ContextMenuStrip = self.menu
        self.icon.MouseClick += self.click
        self.form.StartPosition = forms.FormStartPosition.Manual
        self.form.FormClosing += self.closing
        self.form.Deactivate += self.blur
        self.form.KeyPreview = True
        self.form.KeyDown += self.key
        self.icon.Visible = True
        self.position()

    def position(self):
        screen = self.forms.Screen.FromPoint(self.forms.Cursor.Position)
        area = screen.WorkingArea
        self.form.Location = self.Point(area.Right - self.form.Width - 12, area.Bottom - self.form.Height - 12)
        scale = self.form.DeviceDpi / 96 if hasattr(self.form, "DeviceDpi") else 1
        self.form.ClientSize = self.Size(round(320*scale), round(160*scale))
        self.form.Location = self.Point(area.Right - self.form.Width - 12, area.Bottom - self.form.Height - 12)

    def show(self, *_):
        self.position()
        self.form.Show()
        self.form.Activate()
        self.form.BringToFront()

    def click(self, sender, event):
        if event.Button == self.forms.MouseButtons.Left:
            if self.form.Visible:
                self.form.Hide()
            elif time.monotonic() - self.last_hide > .20:
                self.show()

    def blur(self, *_):
        if not self.exiting and self.form.Visible:
            self.last_hide = time.monotonic()
            self.form.Hide()

    def key(self, sender, event):
        if event.KeyCode == self.forms.Keys.Escape:
            self.form.Hide()

    def closing(self, sender, event):
        if not self.exiting and event.CloseReason == self.forms.CloseReason.UserClosing:
            event.Cancel = True
            self.form.Hide()
        else:
            self.icon.Visible = False
            self.icon.Dispose()

    def quit(self, *_):
        self.exiting = True
        self.form.Close()


def setup(window):
    global tray
    try:
        from webview.platforms import winforms
        if winforms.renderer != "edgechromium":
            alert("Instale o Microsoft Edge WebView2 Runtime e abra o Brisa novamente.")
            window.native.Shown += close_unsupported
            return
        tray = Tray(window)
    except Exception as exc:
        alert("Falha na área de notificação (" + type(exc).__name__ + "). Extraia novamente o ZIP completo.")


def close_unsupported(sender, event):
    sender.Close()


def main():
    import webview
    from brisa import Bridge, page
    class WindowsBridge(Bridge):
        def hide(self):
            if tray is not None:
                win.hide()

    win = webview.create_window("Brisa", html=page(), js_api=WindowsBridge(), width=320, height=160,
        min_size=(200,100), resizable=False, frameless=True, easy_drag=False,
        on_top=True, background_color="#191D36", shadow=True)
    win.events.before_show += setup
    webview.start(gui="edgechromium", private_mode=True, icon=str(ROOT / "Brisa.ico"))


if __name__ == "__main__":
    # pythonw.exe may not have a console attached.
    import os
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    instance = kernel.CreateMutexW(None, False, "Local\\Brisa-Walkerzito-ThinQ")
    if instance and ctypes.get_last_error() == 183:
        alert("O Brisa já está aberto. Procure o floco de neve perto do relógio ou nos ícones ocultos.")
        sys.exit(0)
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = sys.stdout
    try:
        main()
    except Exception as exc:
        alert("Não foi possível abrir o Brisa (" + type(exc).__name__ + "). Confira o WebView2 e a pasta runtime.")
