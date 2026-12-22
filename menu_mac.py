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
        # Keep the original WKWebView and its LG session alive between clicks.
        self.view = self.host.contentView()
        self.host.setContentView_(AK.NSView.alloc().initWithFrame_(self.view.frame()))
        size = (320, 160)
        rect = ((0, 0), size)
        self.view.setFrame_(rect)
        self.view.setAutoresizingMask_(AK.NSViewWidthSizable | AK.NSViewHeightSizable)
        material = AK.NSVisualEffectView.alloc().initWithFrame_(rect)
        material.setMaterial_(AK.NSVisualEffectMaterialPopover)
        material.setBlendingMode_(AK.NSVisualEffectBlendingModeBehindWindow)
        material.setState_(AK.NSVisualEffectStateActive)
        material.addSubview_(self.view)
        self.controller = AK.NSViewController.alloc().init()
        self.controller.setView_(material)
        self.popover = AK.NSPopover.alloc().init()
        self.popover.setContentViewController_(self.controller)
        self.popover.setContentSize_(size)
        self.popover.setBehavior_(AK.NSPopoverBehaviorTransient)
        self.popover.setAppearance_(AK.NSAppearance.appearanceNamed_(AK.NSAppearanceNameDarkAqua))
        self.popover.setDelegate_(self)
        self.show_panel()

    @objc.python_method
    def show_panel(self):
        button = self.item.button()
        self.app.activateIgnoringOtherApps_(True)
        self.popover.showRelativeToRect_ofView_preferredEdge_(button.bounds(), button, NS.NSMinYEdge)
        button.highlight_(True)
        if self.view.window():
            self.view.window().makeKeyWindow()

    def popoverDidClose_(self, notification):
        self.item.button().highlight_(False)

    @objc.IBAction
    def toggleBrisa_(self, sender):
        event = self.app.currentEvent()
        if event and (event.type() == AK.NSRightMouseUp or event.modifierFlags() & AK.NSControlKeyMask):
            self.menu.popUpMenuPositioningItem_atLocation_inView_(None, (0, 0), sender)
        elif self.popover.isShown():
            self.hideBrisa_(sender)
        else:
            self.show_panel()

    @objc.IBAction
    def hideBrisa_(self, sender):
        self.popover.performClose_(sender)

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
