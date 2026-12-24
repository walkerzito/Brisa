"""Integração com a barra de menus do macOS."""
import AppKit as AK
import Foundation as NS
import objc
from PyObjCTools import AppHelper

_controller = None


class BrisaMenuController(AK.NSObject):
    @objc.python_method
    def install(self, window):
        self.host = window.native
        self.app = AK.NSApplication.sharedApplication()
        self.item = AK.NSStatusBar.systemStatusBar().statusItemWithLength_(AK.NSVariableStatusItemLength)
        button = self.item.button()
        button.setTitle_("❄")
        if hasattr(AK.NSImage, "imageWithSystemSymbolName_accessibilityDescription_"):
            icon = AK.NSImage.imageWithSystemSymbolName_accessibilityDescription_("snowflake", "Brisa")
            if icon:
                icon.setTemplate_(True)
                button.setImage_(icon)
                button.setTitle_("")
        button.setToolTip_("Brisa • Clique para abrir ou ocultar. Clique direito para encerrar.")
        button.setTarget_(self)
        button.setAction_("toggleBrisa:")
        button.sendActionOn_(AK.NSLeftMouseUpMask | AK.NSRightMouseUpMask)
        self.menu = AK.NSMenu.alloc().initWithTitle_("Brisa")
        try:
            bundle = NS.NSBundle.mainBundle()
            if bundle.objectForInfoDictionaryKey_("SUPublicEDKey"):
                framework = NS.NSBundle.bundleWithPath_(bundle.privateFrameworksPath() + "/Sparkle.framework")
                if not framework.load():
                    raise RuntimeError("Sparkle indisponível")
                cls = objc.lookUpClass("SPUStandardUpdaterController")
                self.updater = cls.alloc().initWithStartingUpdater_updaterDelegate_userDriverDelegate_(True, None, None)
                update = self.menu.addItemWithTitle_action_keyEquivalent_("Buscar atualizações…", "checkForUpdates:", "")
                update.setTarget_(self.updater)
        except Exception:
            self.menu.addItemWithTitle_action_keyEquivalent_("Atualizador indisponível", None, "")
        quit_item = self.menu.addItemWithTitle_action_keyEquivalent_("Encerrar Brisa", "quitBrisa:", "")
        quit_item.setTarget_(self)
        self.app.setActivationPolicy_(AK.NSApplicationActivationPolicyAccessory)
        self.host.setStyleMask_(AK.NSWindowStyleMaskBorderless)
        self.host.setOpaque_(False)
        self.host.setBackgroundColor_(AK.NSColor.clearColor())
        self.host.setHasShadow_(False)
        self.host.setLevel_(AK.NSFloatingWindowLevel)
        self.host.setCollectionBehavior_(AK.NSWindowCollectionBehaviorCanJoinAllSpaces |
                                         AK.NSWindowCollectionBehaviorFullScreenAuxiliary)
        self.host.setMovable_(False)
        self.stage = 0
        self.over = None
        views = [self.host.contentView()]
        self.browser = None
        while views:
            view = views.pop()
            if hasattr(view, "evaluateJavaScript_completionHandler_"):
                self.browser = view
                break
            views.extend(view.subviews())
        self.show_panel()
        self.timer = NS.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.04, self, "trackPointer:", None, True)

    @objc.python_method
    def show_panel(self):
        screen = self.item.button().window().screen() or AK.NSScreen.mainScreen()
        frame = screen.visibleFrame()
        x = frame.origin.x + frame.size.width - 360
        y = frame.origin.y + (frame.size.height - 490) / 2
        self.host.setFrame_display_(((x, y), (360, 490)), True)
        self.host.setIgnoresMouseEvents_(False)
        self.host.makeKeyAndOrderFront_(None)

    @objc.typedSelector(b'v@:@')
    def trackPointer_(self, timer):
        if not self.host.isVisible() or AK.NSEvent.pressedMouseButtons():
            return
        point = self.host.mouseLocationOutsideOfEventStream()
        y = 490 - point.y
        width, height = [(56, 150), (248, 300), (359, 370)][self.stage]
        inside = (360-width <= point.x <= 360 and abs(y-226) <= height/2)
        if self.stage:
            inside |= (point.x-317)**2 + (y-266-height/2)**2 <= 26**2
        if self.over != inside and self.browser is not None:
            self.over = inside
            script = "window.hubHover && window.hubHover(" + ("true" if inside else "false") + ")"
            self.browser.evaluateJavaScript_completionHandler_(script, None)
        if bool(self.host.ignoresMouseEvents()) == inside:
            self.host.setIgnoresMouseEvents_(not inside)

    @objc.IBAction
    def toggleBrisa_(self, sender):
        event = self.app.currentEvent()
        if event and (event.type() == AK.NSRightMouseUp or event.modifierFlags() & AK.NSControlKeyMask):
            self.menu.popUpMenuPositioningItem_atLocation_inView_(None, (0, 0), sender)
        elif self.host.isVisible():
            self.hideBrisa_(sender)
        else:
            self.show_panel()

    @objc.IBAction
    def hideBrisa_(self, sender):
        self.over = None
        self.host.orderOut_(None)

    @objc.IBAction
    def quitBrisa_(self, sender):
        self.app.terminate_(None)


def _install(window):
    global _controller
    _controller = BrisaMenuController.alloc().init()
    try:
        _controller.install(window)
    except Exception:
        # Keep controls accessible on systems without popover support.
        host = window.native
        if hasattr(_controller, "view"):
            host.setContentView_(_controller.view)
        if hasattr(_controller, "item"):
            AK.NSStatusBar.systemStatusBar().removeStatusItem_(_controller.item)
        AK.NSApplication.sharedApplication().setActivationPolicy_(AK.NSApplicationActivationPolicyRegular)
        host.setOpaque_(True)
        host.setBackgroundColor_(AK.NSColor.darkGrayColor())
        host.makeKeyAndOrderFront_(None)


def start_menu(window):
    window.events.loaded.wait()
    AppHelper.callAfter(_install, window)
