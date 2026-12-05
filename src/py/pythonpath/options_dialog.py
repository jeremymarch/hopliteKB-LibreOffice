# -*- coding: utf-8 -*-
import sys
import traceback

import hoplite_accent
import unohelper
from com.sun.star.awt import XContainerWindowEventHandler
from com.sun.star.beans import PropertyValue
from com.sun.star.lang import XServiceInfo


SETTINGS_NODE = "/com.philolog.hoplitekb.ExtensionData/Leaves/HKBSettingsNode"

# config property names: the diacritic key names are also the ids of the text fields in the dialog
KEY_NAMES = ("roughKey", "smoothKey", "acuteKey", "graveKey", "circumflexKey", "macronKey", "breveKey", "iotaKey", "diaeresisKey")
# UnicodeMode2 replaced UnicodeMode to reset existing users once to Precomposed
CFG_NAMES = ("UnicodeMode2",) + KEY_NAMES
# config.xcs holds the defaults; these are only used if a key has been saved as an empty string
DEFAULT_DIACRITIC_KEYS = ("1", "2", "3", "4", "5", "6", "7", "8", "9")


def create(ctx, *args, imple_name, service_name, on_options_changed, reload_diacritics_keys):
    """Creates the options dialog handler.

    on_options_changed() and reload_diacritics_keys() are functions which are passed in from hoplitekb.py

    """

    global IMPLE_NAME
    global SERVICE_NAME
    IMPLE_NAME = imple_name
    SERVICE_NAME = service_name
    dh = DialogHandler(ctx, on_options_changed, reload_diacritics_keys, *args)
    return dh


class DialogHandler(unohelper.Base, XServiceInfo, XContainerWindowEventHandler):
    METHODNAME = "external_event"

    def __init__(self, ctx, on_options_changed, reload_diacritics_keys, *args):
        self.ctx = ctx
        self.on_options_changed = on_options_changed
        self.reload_diacritics_keys = reload_diacritics_keys
        self.smgr = ctx.getServiceManager()
        self.readConfig, self.writeConfig = createConfigAccessor(ctx, self.smgr, SETTINGS_NODE)

    def load_into_dialog(self, dialog):
        """Show the saved settings (or defaults) in the dialog."""
        values = self.readConfig(*CFG_NAMES)
        umode = values[0]
        dialog.getControl("PrecomposedOption").getModel().State = int(umode not in ("PrecomposedPUA", "CombiningOnly"))
        dialog.getControl("PrecomposedPUAOption").getModel().State = int(umode == "PrecomposedPUA")
        dialog.getControl("CombiningOption").getModel().State = int(umode == "CombiningOnly")
        for name, value, default in zip(KEY_NAMES, values[1:], DEFAULT_DIACRITIC_KEYS):
            dialog.getControl(name).getModel().Text = value or default

    def save_from_dialog(self, dialog):
        """Save the dialog's settings and apply them."""
        if dialog.getControl("PrecomposedPUAOption").getModel().State == 1:  # == 1 instead of True to satisfy flake8
            umode = "PrecomposedPUA"
            self.on_options_changed(hoplite_accent.UnicodeMode.PRECOMPOSED_WITH_PUA)  # 1
        elif dialog.getControl("CombiningOption").getModel().State == 1:
            umode = "CombiningOnly"
            self.on_options_changed(hoplite_accent.UnicodeMode.COMBINING_ONLY)  # 2
        else:
            umode = "Precomposed"
            self.on_options_changed(hoplite_accent.UnicodeMode.PRECOMPOSED)  # 0

        keys = [str(dialog.getControl(name).getModel().Text) for name in KEY_NAMES]
        self.writeConfig(CFG_NAMES, tuple([umode] + keys))
        self.reload_diacritics_keys()

    # XContainerWindowEventHandler
    def callHandlerMethod(self, dialog, eventname, methodname):
        """Handle initialize and button press events from the options dialog."""

        if methodname == self.METHODNAME:
            try:
                if eventname in ("initialize", "back"):
                    self.load_into_dialog(dialog)
                elif eventname == "ok":
                    self.save_from_dialog(dialog)
            except Exception:
                traceback.print_exc(file=sys.stderr)
                return False
        return True

    def getSupportedMethodNames(self):
        return (self.METHODNAME,)

    # XServiceInfo
    def getImplementationName(self):
        return IMPLE_NAME

    def supportsService(self, name):
        return name == SERVICE_NAME

    def getSupportedServiceNames(self):
        return (SERVICE_NAME,)


def createConfigAccessor(ctx, smgr, rootpath):
    cp = smgr.createInstanceWithContext("com.sun.star.configuration.ConfigurationProvider", ctx)
    node = PropertyValue(Name="nodepath", Value=rootpath)
    root = cp.createInstanceWithArguments("com.sun.star.configuration.ConfigurationUpdateAccess", (node,))

    def readConfig(*args):
        if len(args) == 1:
            return root.getHierarchicalPropertyValue(*args)
        elif len(args) > 1:
            return root.getHierarchicalPropertyValues(args)

    def writeConfig(names, values):
        try:
            if isinstance(names, tuple):
                root.setHierarchicalPropertyValues(names, values)
            else:
                root.setHierarchicalPropertyValue(names, values)
            root.commitChanges()
        except Exception:
            traceback.print_exc(file=sys.stderr)
    return readConfig, writeConfig
